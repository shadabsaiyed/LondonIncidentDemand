WITH RECURSIVE mondays(week) AS (
  SELECT '2018-01-01'
  UNION ALL SELECT date(week,'+7 days') FROM mondays WHERE week < '2023-12-18'
), categories(category) AS (
  VALUES ('Fire'), ('False Alarm'), ('Special Service')
), counts AS (
  SELECT date(day,'-6 days','weekday 1') AS week, category, SUM(n) AS n
  FROM daily GROUP BY 1, 2
)
SELECT m.week, c.category, COALESCE(t.n,0) AS n
FROM mondays m CROSS JOIN categories c
LEFT JOIN counts t ON t.week=m.week AND t.category=c.category
ORDER BY c.category, m.week;
