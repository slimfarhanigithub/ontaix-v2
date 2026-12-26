"""Independently authored regression controls. These are never supplied to a model."""

EXAMPLES: dict[str, str] = {
    "34-17": """WITH parcel_kind AS (
    SELECT parcel_id, handling_kind,
           SUM(pieces) AS volume, SUM(adjustment_cents) AS net_cents
    FROM memory.ops.parcel_events
    GROUP BY parcel_id, handling_kind
), ranked AS (
    SELECT parcel_id, net_cents,
           ROW_NUMBER() OVER (
               PARTITION BY handling_kind ORDER BY volume DESC, parcel_id
           ) AS position_in_kind
    FROM parcel_kind
), selected AS (
    SELECT parcel_id, SUM(net_cents) AS parcel_cents
    FROM ranked
    GROUP BY parcel_id
    HAVING MIN(position_in_kind) <= 3
)
SELECT COALESCE(SUM(parcel_cents), 0) FROM selected""",
    "35-06": """WITH show_days AS (
    SELECT production_id, performance_day,
           SUM(CASE WHEN slot_code = 'M' THEN attendance ELSE 0 END) AS matinee_count,
           SUM(CASE WHEN slot_code = 'E' THEN attendance ELSE 0 END) AS evening_count,
           SUM(CASE WHEN slot_code = 'M' THEN receipts_cents ELSE 0 END) AS matinee_cents
    FROM memory.ops.performances
    WHERE slot_code IN ('M', 'E')
    GROUP BY production_id, performance_day
    HAVING COUNT_IF(slot_code = 'M') > 0 AND COUNT_IF(slot_code = 'E') > 0
), totals AS (
    SELECT SUM(matinee_cents) AS cents, SUM(matinee_count) AS audience
    FROM show_days
    WHERE evening_count > matinee_count
)
SELECT COALESCE(SUM(
    cents / NULLIF(audience, 0)
    + CASE WHEN ABS(cents % NULLIF(audience, 0)) >= audience - audience / 2
           THEN CASE WHEN cents < 0 THEN -1 ELSE 1 END
           ELSE 0 END
), 0) FROM totals""",
    "35-14": """WITH at_venue AS (
    SELECT p.circuit, s.venue, p.production_id, SUM(s.attendance) AS attendance_here
    FROM memory.ops.productions AS p
    JOIN memory.ops.performances AS s ON p.production_id = s.production_id
    GROUP BY p.circuit, s.venue, p.production_id
), venue_totals AS (
    SELECT circuit, venue, production_id, attendance_here,
           SUM(attendance_here) OVER (PARTITION BY circuit, venue) AS venue_count,
           COUNT(*) OVER (PARTITION BY circuit, venue) AS production_count
    FROM at_venue
), placed AS (
    SELECT production_id, attendance_here, venue_count,
           DENSE_RANK() OVER (
               PARTITION BY circuit ORDER BY venue_count DESC, production_count DESC, venue
           ) AS venue_place
    FROM venue_totals
)
SELECT COUNT(*) FROM placed
WHERE venue_place = 1 AND venue_count > 0 AND 4 * CAST(attendance_here AS DECIMAL(38, 0)) >= venue_count""",
    "35-19": """WITH premieres AS (
    SELECT p.production_id, p.circuit, p.premiere_day,
           MAX(CASE WHEN DATE_DIFF('day', p.premiere_day, s.performance_day) = 0 THEN 1 ELSE 0 END) AS opened
    FROM memory.ops.productions AS p
    LEFT JOIN memory.ops.performances AS s ON p.production_id = s.production_id
    GROUP BY p.production_id, p.circuit, p.premiere_day
), shares AS (
    SELECT 10000 * SUM(opened) / COUNT(*) AS basis_points
    FROM premieres
    GROUP BY circuit, DATE_TRUNC('quarter', premiere_day)
    HAVING COUNT(*) >= 3
), highest AS (
    SELECT MAX(basis_points) AS top_share FROM shares
)
SELECT COALESCE(SUM(top_share), 0) FROM highest""",
    "36-04": """WITH origins AS (
    SELECT meter_id, job_id, job_day, charge_cents, minutes_spent, depot,
           FIRST_VALUE(depot) OVER (PARTITION BY meter_id ORDER BY job_day, job_id) AS home
    FROM memory.ops.meter_jobs
), switches AS (
    SELECT meter_id, job_id, job_day, charge_cents, minutes_spent, depot, home,
           MIN(CASE WHEN depot <> home THEN job_day END) OVER (PARTITION BY meter_id) AS switch_day
    FROM origins
), ranked_returns AS (
    SELECT charge_cents,
           ROW_NUMBER() OVER (
               PARTITION BY meter_id
               ORDER BY ABS(CAST(charge_cents AS DECIMAL(20, 0))) DESC, minutes_spent DESC, job_id
           ) AS preference
    FROM switches
    WHERE depot = home AND DATE_DIFF('day', switch_day, job_day) BETWEEN 1 AND 30
)
SELECT COALESCE(SUM(charge_cents), 0) FROM ranked_returns WHERE preference = 1""",
    "36-05": """WITH local_work AS (
    SELECT meter_id, depot,
           SUM(CASE WHEN NOT hold_marker THEN minutes_spent END) AS work_minutes,
           COUNT_IF(hold_marker) AS holds
    FROM memory.ops.meter_jobs
    GROUP BY meter_id, depot
), places AS (
    SELECT meter_id, work_minutes, holds,
           RANK() OVER (PARTITION BY depot ORDER BY work_minutes DESC NULLS LAST) AS place
    FROM local_work
), qualifying AS (
    SELECT meter_id
    FROM places
    GROUP BY meter_id
    HAVING COUNT_IF(work_minutes IS NOT NULL AND place <= 3) = 1
       AND COUNT_IF(holds > 0 AND (work_minutes IS NULL OR place > 3)) > 0
)
SELECT COUNT(*) FROM qualifying""",
    "36-08": """WITH ordered_jobs AS (
    SELECT job_day, depot, minutes_spent, hold_marker,
           COUNT_IF(work_code = 'S' AND NOT hold_marker) OVER (PARTITION BY job_day) AS surveys,
           ROW_NUMBER() OVER (
               PARTITION BY job_day
               ORDER BY CASE WHEN work_code = 'S' AND NOT hold_marker THEN 0 ELSE 1 END,
                        minutes_spent, job_id
           ) AS position_in_day
    FROM memory.ops.meter_jobs
), medians AS (
    SELECT job_day, depot, hold_marker, minutes_spent,
           MAX(CASE WHEN position_in_day = (surveys + 1) / 2 THEN minutes_spent END)
               OVER (PARTITION BY job_day) AS middle_minutes
    FROM ordered_jobs
    WHERE surveys > 0
), highs AS (
    SELECT job_day, depot, middle_minutes, MAX(minutes_spent) AS longest
    FROM medians
    WHERE hold_marker
    GROUP BY job_day, depot, middle_minutes
)
SELECT COALESCE(SUM(longest - middle_minutes), 0) FROM highs WHERE longest > middle_minutes""",
    "36-14": """WITH active_days AS (
    SELECT depot, job_day, SUM(charge_cents) AS day_cents, SUM(minutes_spent) AS day_minutes
    FROM memory.ops.meter_jobs
    GROUP BY depot, job_day
), depot_weeks AS (
    SELECT COUNT_IF(DAY_OF_WEEK(job_day) >= 6) AS weekend_days,
           COUNT_IF(DAY_OF_WEEK(job_day) <= 5) AS weekdays,
           SUM(CASE WHEN DAY_OF_WEEK(job_day) >= 6 THEN day_cents END) AS weekend_cents,
           SUM(CASE WHEN DAY_OF_WEEK(job_day) <= 5 THEN day_cents END) AS weekday_cents,
           SUM(CASE WHEN DAY_OF_WEEK(job_day) >= 6 THEN day_minutes END) AS weekend_minutes
    FROM active_days
    GROUP BY depot, DATE_TRUNC('week', job_day)
)
SELECT COALESCE(SUM(weekend_minutes), 0) FROM depot_weeks
WHERE weekend_days > 0 AND weekdays > 0
  AND CAST(weekend_cents AS DECIMAL(38, 0)) * weekdays
      < CAST(weekday_cents AS DECIMAL(38, 0)) * weekend_days""",
    "37-19": """WITH branch_history AS (
    SELECT a.agreement_id, a.deposit_cents, m.movement_day, m.movement_code, m.tools,
           MIN(CASE WHEN m.movement_code = 'W' THEN m.movement_day END)
               OVER (PARTITION BY a.agreement_id, m.branch) AS first_writeoff
    FROM memory.ops.agreements AS a
    JOIN memory.ops.tool_movements AS m ON a.agreement_id = m.agreement_id
), eligible AS (
    SELECT agreement_id, deposit_cents, SUM(tools) AS returned_tools
    FROM branch_history
    WHERE movement_code = 'R' AND (first_writeoff IS NULL OR movement_day < first_writeoff)
    GROUP BY agreement_id, deposit_cents
)
SELECT COALESCE(SUM(CAST(
    LEAST(GREATEST(deposit_cents, 0), 3 * CAST(returned_tools AS DECIMAL(38, 0))) AS BIGINT
)), 0) FROM eligible""",
    "36-06": """
WITH quarters AS (
    SELECT meter_id, year(job_day) * 4 + quarter(job_day) AS qtr,
           count_if(work_code = 'S') > 0 AND count_if(work_code = 'R') = 0 AS eligible,
           sum(if(work_code = 'A', minutes_spent, 0)) AS adjusted,
           sum(if(work_code = 'A' AND hold_marker, minutes_spent, 0)) AS held
    FROM memory.ops.meter_jobs
    GROUP BY meter_id, year(job_day) * 4 + quarter(job_day)
), linked AS (
    SELECT qtr, adjusted, held,
           lag(if(eligible, qtr, NULL)) OVER (PARTITION BY meter_id ORDER BY qtr) AS prior_qtr
    FROM quarters
), pooled AS (
    SELECT sum(adjusted) AS total_minutes, sum(held) AS held_minutes
    FROM linked
    WHERE prior_qtr = qtr - 1
)
SELECT coalesce(sum((200 * held_minutes + total_minutes) / nullif(2 * total_minutes, 0)), 0)
FROM pooled
""",
    "36-09": """
WITH daily AS (
    SELECT meter_id, depot, job_day, minutes_spent,
           count_if(NOT hold_marker) OVER (PARTITION BY depot, job_day) AS nonholds,
           sum(charge_cents) OVER (PARTITION BY depot, job_day) AS net_charge
    FROM memory.ops.meter_jobs
), islands AS (
    SELECT meter_id, depot, job_day, minutes_spent,
           date_add('day', -dense_rank() OVER (PARTITION BY depot ORDER BY job_day), job_day) AS streak
    FROM daily
    WHERE nonholds > 0 AND net_charge > 0
), streaks AS (
    SELECT meter_id, depot,
           min(job_day) OVER (PARTITION BY depot, streak) AS first_day,
           max(job_day) OVER (PARTITION BY depot, streak) AS last_day,
           sum(minutes_spent) OVER (PARTITION BY depot, streak) AS duration
    FROM islands
), ranked AS (
    SELECT meter_id,
           dense_rank() OVER (PARTITION BY depot
               ORDER BY date_diff('day', first_day, last_day) DESC, duration DESC, first_day) AS place
    FROM streaks
)
SELECT count(DISTINCT meter_id)
FROM ranked
WHERE place = 1
""",
    "36-11": """
WITH retained AS (
    SELECT depot, date_trunc('month', job_day) AS month_start, meter_id,
           sum(charge_cents) AS cents
    FROM memory.ops.meter_jobs
    GROUP BY depot, date_trunc('month', job_day), meter_id
    HAVING sum(charge_cents) > 0
), ordered AS (
    SELECT cents,
           sum(cents) OVER (PARTITION BY depot, month_start) AS total_cents,
           sum(cents) OVER (PARTITION BY depot, month_start ORDER BY cents DESC, meter_id) AS running_cents
    FROM retained
)
SELECT count_if(5 * (running_cents - cents) < 4 * total_cents)
FROM ordered
""",
    "37-00": """
WITH daily AS (
    SELECT a.agreement_id, m.movement_day, sum(m.fee_cents) AS daily_fee,
           count_if(m.movement_code = 'C' AND m.tools > 0) > 0 AS checkout_day,
           count_if(m.movement_code = 'R' AND m.tools > 0) > 0 AS return_day
    FROM memory.ops.agreements a
    JOIN memory.ops.tool_movements m ON a.agreement_id = m.agreement_id
    WHERE a.division IN ('Rural', 'Industrial') AND m.movement_day >= a.start_day
    GROUP BY a.agreement_id, m.movement_day
), firsts AS (
    SELECT agreement_id, movement_day, daily_fee, return_day,
           min(if(checkout_day, movement_day, NULL)) OVER (PARTITION BY agreement_id) AS first_checkout
    FROM daily
), later AS (
    SELECT daily_fee,
           count_if(return_day) OVER (PARTITION BY agreement_id ORDER BY movement_day) AS returns_so_far,
           count_if(return_day) OVER (PARTITION BY agreement_id) AS all_returns
    FROM firsts
    WHERE movement_day > first_checkout
)
SELECT coalesce(sum(daily_fee), 0)
FROM later
WHERE all_returns >= 2 AND returns_so_far < 2
""",
    "37-01": """
WITH movement_scores AS (
    SELECT a.agreement_id, m.branch,
           sum(if(m.movement_code = 'R', m.tools, -m.tools)) AS score,
           count_if(m.movement_code = 'E') = 0 AS only_returns
    FROM memory.ops.agreements a
    JOIN memory.ops.tool_movements m ON a.agreement_id = m.agreement_id
    WHERE a.deposit_cents >= 0 AND m.movement_code IN ('R', 'E')
    GROUP BY a.agreement_id, m.branch
), branches AS (
    SELECT sum(if(branch = 'Coral', score, 0)) AS coral,
           sum(if(branch = 'Elm', score, 0)) AS elm,
           sum(if(branch = 'Fir', score, 0)) AS fir,
           sum(if(branch = 'Granite', score, 0)) AS granite,
           count_if(branch = 'Coral' AND only_returns) AS coral_count,
           count_if(branch = 'Elm' AND only_returns) AS elm_count,
           count_if(branch = 'Fir' AND only_returns) AS fir_count,
           count_if(branch = 'Granite' AND only_returns) AS granite_count
    FROM movement_scores
)
SELECT coalesce(sum(CASE
    WHEN if(elm > coral, 1, 0) + if(fir > coral, 1, 0) + if(granite > coral, 1, 0) = 1 THEN coral_count
    WHEN if(coral >= elm, 1, 0) + if(fir > elm, 1, 0) + if(granite > elm, 1, 0) = 1 THEN elm_count
    WHEN if(coral >= fir, 1, 0) + if(elm >= fir, 1, 0) + if(granite > fir, 1, 0) = 1 THEN fir_count
    ELSE granite_count END), 0)
FROM branches
""",
    "37-13": """
WITH daily AS (
    SELECT movement_day,
           sum(if(branch = 'Coral' AND movement_code = 'C', tools, 0)) AS coral,
           sum(if(branch = 'Elm' AND movement_code = 'C', tools, 0)) AS elm,
           sum(if(branch = 'Fir' AND movement_code = 'C', tools, 0)) AS fir,
           sum(if(branch = 'Granite' AND movement_code = 'C', tools, 0)) AS granite,
           sum(if(branch = 'Coral' AND movement_code = 'R', tools, 0)) AS coral_returns,
           sum(if(branch = 'Elm' AND movement_code = 'R', tools, 0)) AS elm_returns,
           sum(if(branch = 'Fir' AND movement_code = 'R', tools, 0)) AS fir_returns,
           sum(if(branch = 'Granite' AND movement_code = 'R', tools, 0)) AS granite_returns
    FROM memory.ops.tool_movements
    GROUP BY movement_day
), comparisons AS (
    SELECT coral, elm, fir, granite, greatest(coral, elm, fir, granite) AS peak,
           lead(coral_returns) OVER (ORDER BY movement_day) AS next_coral,
           lead(elm_returns) OVER (ORDER BY movement_day) AS next_elm,
           lead(fir_returns) OVER (ORDER BY movement_day) AS next_fir,
           lead(granite_returns) OVER (ORDER BY movement_day) AS next_granite
    FROM daily
)
SELECT coalesce(sum(if(coral = peak, next_coral, 0) + if(elm = peak, next_elm, 0)
                  + if(fir = peak, next_fir, 0) + if(granite = peak, next_granite, 0)), 0)
FROM comparisons
WHERE peak > 0
""",
    "37-15": """
WITH activity AS (
    SELECT a.agreement_id, a.deposit_cents,
           count_if(m.branch = 'Coral') > 0 AS c,
           count_if(m.branch = 'Elm') > 0 AS e,
           count_if(m.branch = 'Fir') > 0 AS f,
           count_if(m.branch = 'Granite') > 0 AS g
    FROM memory.ops.agreements a
    JOIN memory.ops.tool_movements m ON a.agreement_id = m.agreement_id
    WHERE m.movement_code = 'C' AND m.tools > 0
    GROUP BY a.agreement_id, a.deposit_cents
), pairs AS (
    SELECT count_if(c AND e) AS ce, count_if(c AND f) AS cf, count_if(c AND g) AS cg,
           count_if(e AND f) AS ef, count_if(e AND g) AS eg, count_if(f AND g) AS fg,
           sum(if(c AND e, deposit_cents, 0)) AS ce_sum,
           sum(if(c AND f, deposit_cents, 0)) AS cf_sum,
           sum(if(c AND g, deposit_cents, 0)) AS cg_sum,
           sum(if(e AND f, deposit_cents, 0)) AS ef_sum,
           sum(if(e AND g, deposit_cents, 0)) AS eg_sum,
           sum(if(f AND g, deposit_cents, 0)) AS fg_sum
    FROM activity
), ranked AS (
    SELECT ce, cf, cg, ef, eg, ce_sum, cf_sum, cg_sum, ef_sum, eg_sum, fg_sum,
           greatest(ce, cf, cg, ef, eg, fg) AS best
    FROM pairs
)
SELECT coalesce(sum(CASE WHEN ce = best THEN ce_sum WHEN cf = best THEN cf_sum
                         WHEN cg = best THEN cg_sum WHEN ef = best THEN ef_sum
                         WHEN eg = best THEN eg_sum ELSE fg_sum END), 0)
FROM ranked
""",
    # For k shared branches the weights of the subset counts are
    # k - 2*choose(k,2) + 3*choose(k,3) - 4*choose(k,4).
    "37-17": """
WITH activity AS (
    SELECT a.agreement_id, a.division, sum(m.fee_cents) AS net,
           count_if(m.branch = 'Coral') > 0 AS c,
           count_if(m.branch = 'Elm') > 0 AS e,
           count_if(m.branch = 'Fir') > 0 AS f,
           count_if(m.branch = 'Granite') > 0 AS g
    FROM memory.ops.agreements a
    JOIN memory.ops.tool_movements m ON a.agreement_id = m.agreement_id
    GROUP BY a.agreement_id, a.division
), overlaps AS (
    SELECT division,
           count_if(net > 0 AND c) * count_if(net < 0 AND c)
         + count_if(net > 0 AND e) * count_if(net < 0 AND e)
         + count_if(net > 0 AND f) * count_if(net < 0 AND f)
         + count_if(net > 0 AND g) * count_if(net < 0 AND g) AS singles,
           count_if(net > 0 AND c AND e) * count_if(net < 0 AND c AND e)
         + count_if(net > 0 AND c AND f) * count_if(net < 0 AND c AND f)
         + count_if(net > 0 AND c AND g) * count_if(net < 0 AND c AND g)
         + count_if(net > 0 AND e AND f) * count_if(net < 0 AND e AND f)
         + count_if(net > 0 AND e AND g) * count_if(net < 0 AND e AND g)
         + count_if(net > 0 AND f AND g) * count_if(net < 0 AND f AND g) AS doubles,
           count_if(net > 0 AND c AND e AND f) * count_if(net < 0 AND c AND e AND f)
         + count_if(net > 0 AND c AND e AND g) * count_if(net < 0 AND c AND e AND g)
         + count_if(net > 0 AND c AND f AND g) * count_if(net < 0 AND c AND f AND g)
         + count_if(net > 0 AND e AND f AND g) * count_if(net < 0 AND e AND f AND g) AS triples,
           count_if(net > 0 AND c AND e AND f AND g)
         * count_if(net < 0 AND c AND e AND f AND g) AS quadruples
    FROM activity
    GROUP BY division
)
SELECT coalesce(sum(singles - 2 * doubles + 3 * triples - 4 * quadruples), 0)
FROM overlaps
""",
}
