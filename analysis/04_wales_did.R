# Difference-in-differences: did the 20mph default limit reduce casualties in Wales?
#
# Units: local authorities (22 in Wales, English districts as controls).
# Outcome: quarterly casualties on roads with a limit of 30mph or less.
# Model: Poisson regression with area and quarter fixed effects,
#        standard errors clustered by local authority.

suppressPackageStartupMessages({
  library(fixest)
  library(data.table)
  library(jsonlite)
})

panel <- fread("data/wales/panel.csv")
panel[, t := year * 10 + quarter]
panel[, q_index := (year - 2016) * 4 + quarter]
panel[, wales := as.integer(country == "Wales")]
panel[, post := as.integer(t >= 20234)]
# quarters relative to 2023 Q4, the first full quarter under the new limit
panel[, rel := q_index - ((2023 - 2016) * 4 + 4)]

low <- panel[band == "low"]
# Main sample: post-pandemic baseline (2022 Q1 to 2023 Q2) against 2023 Q4 to 2025 Q4.
# Before 2020 Wales was falling faster than England, so older years would bias the comparison.
main_sample <- low[year >= 2022 & t != 20233 & london == 0]
long_sample <- low[!(year %in% c(2020, 2021)) & t != 20233 & london == 0]

pct <- function(b) 100 * (exp(b) - 1)

tidy_did <- function(m, label, term = "wales:post") {
  ct <- coeftable(m)
  b <- ct[term, "Estimate"]; se <- ct[term, "Std. Error"]
  list(
    model = label,
    pct_effect = round(pct(b), 1),
    ci_low = round(pct(b - 1.96 * se), 1),
    ci_high = round(pct(b + 1.96 * se), 1),
    p_value = signif(ct[term, ncol(ct)], 3),
    n_obs = nobs(m)
  )
}

# 1. Main estimate
m_main <- fepois(casualties ~ wales:post | la_code + q_index, data = main_sample, cluster = ~la_code)
print(summary(m_main))

# 2. Robustness checks
m_london <- fepois(casualties ~ wales:post | la_code + q_index,
                   data = low[year >= 2022 & t != 20233], cluster = ~la_code)
m_coll <- fepois(collisions ~ wales:post | la_code + q_index, data = main_sample, cluster = ~la_code)
m_ksi <- fepois(ksi_collisions ~ wales:post | la_code + q_index, data = main_sample, cluster = ~la_code)
long_sample[, wales_trend := wales * q_index]
m_trend <- fepois(casualties ~ wales:post + wales_trend | la_code + q_index,
                  data = long_sample, cluster = ~la_code)
m_long <- fepois(casualties ~ wales:post | la_code + q_index, data = long_sample, cluster = ~la_code)

# 3. Placebo: faster roads, where the limit did not change
high_sample <- panel[band == "high" & year >= 2022 & t != 20233 & london == 0]
m_placebo <- fepois(casualties ~ wales:post | la_code + q_index, data = high_sample, cluster = ~la_code)

# 3b. Net effect: all roads combined (slow-road gains minus any displacement to faster roads)
all_sample <- panel[year >= 2022 & t != 20233 & london == 0,
                    .(casualties = sum(casualties)), by = .(la_code, q_index, wales, post)]
m_all <- fepois(casualties ~ wales:post | la_code + q_index, data = all_sample, cluster = ~la_code)

# 4. Triple difference: compare slow and fast roads within each area and quarter
ddd <- function(d) {
  d <- copy(d)
  d[, low_road := as.integer(band == "low")]
  fepois(casualties ~ wales:post:low_road | la_code^q_index + la_code^band + q_index^band,
         data = d, cluster = ~la_code)
}
m_ddd <- ddd(panel[year >= 2022 & t != 20233 & london == 0])
m_ddd_long <- ddd(panel[!(year %in% c(2020, 2021)) & t != 20233 & london == 0])
print(summary(m_ddd))

results <- list(
  tidy_did(m_main, "Main estimate: casualties, roads 30mph or less"),
  tidy_did(m_london, "Including London boroughs as controls"),
  tidy_did(m_coll, "Outcome: collisions instead of casualties"),
  tidy_did(m_ksi, "Outcome: fatal and serious collisions"),
  tidy_did(m_trend, "Longer baseline (2016 to 2019 added) with a Wales trend"),
  tidy_did(m_ddd, "Triple difference: slow vs fast roads within each area", "wales:post:low_road"),
  tidy_did(m_ddd_long, "Triple difference, longer baseline", "wales:post:low_road"),
  tidy_did(m_placebo, "Placebo: roads above 30mph"),
  tidy_did(m_all, "Net effect: all roads combined"),
  tidy_did(m_long, "Longer baseline, no trend (biased by earlier divergence)")
)

# 5. Event study: one estimate per quarter, reference = 2023 Q2
es <- fepois(casualties ~ i(rel, wales, ref = -2) | la_code + q_index,
             data = long_sample, cluster = ~la_code)
ct <- as.data.frame(coeftable(es))
ct$rel <- as.integer(sub("rel::(-?[0-9]+):wales", "\\1", rownames(ct)))
lookup <- unique(low[, .(rel, year, quarter)])
ct <- merge(ct, lookup, by = "rel")
event <- data.frame(
  rel = ct$rel,
  period = paste0(ct$year, " Q", ct$quarter),
  date = sprintf("%d-%02d-15", ct$year, (ct$quarter - 1) * 3 + 2),
  pct = round(pct(ct$Estimate), 1),
  ci_low = round(pct(ct$Estimate - 1.96 * ct$`Std. Error`), 1),
  ci_high = round(pct(ct$Estimate + 1.96 * ct$`Std. Error`), 1)
)
event <- rbind(event, data.frame(rel = -2, period = "2023 Q2", date = "2023-05-15",
                                 pct = 0, ci_low = 0, ci_high = 0))
event <- event[order(event$rel), ]

post_low <- main_sample[wales == 1 & post == 1, sum(casualties)] / 2.25   # 9 quarters = 2.25 years
post_all <- all_sample[wales == 1 & post == 1, sum(casualties)] / 2.25
avoided <- function(m, base) {
  b <- coef(m)[["wales:post"]]; se <- sqrt(vcov(m)[["wales:post", "wales:post"]])
  f <- function(x) round(base * (1 / exp(x) - 1))
  list(central = f(b), low = f(b + 1.96 * se), high = f(b - 1.96 * se))
}
out <- list(
  results = results,
  avoided_per_year_slow_roads = avoided(m_main, post_low),
  avoided_per_year_all_roads = avoided(m_all, post_all),
  event_study = event,
  n_wales = uniqueN(main_sample[wales == 1]$la_code),
  n_england = uniqueN(main_sample[wales == 0]$la_code),
  fixest_version = as.character(packageVersion("fixest"))
)
write_json(out, "data/wales/did_results.json", auto_unbox = TRUE, digits = NA, pretty = FALSE)
cat("wrote data/wales/did_results.json\n")
