SELECT method, count(target), sum(hit1), sum(hit3),
       sum(target IS NULL), sum(target IS NULL AND answered=1),
       sum(target IS NOT NULL AND gold=prediction)
FROM runs GROUP BY method ORDER BY method;
