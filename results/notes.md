# Baseline failure analysis (first 200 Spider dev questions)

Baseline: 58.0% execution accuracy (116/200) with the corrected comparer; 52.5% with the original strict comparer.
After rescoring there are 84 misses: 38 run but wrong result, 43 wrong column, 2 ambiguous column, 1 wrong table.
Note: results/failures.txt was generated from the original strict run (95 entries), so it includes the 11 scoring artifacts.

## Patterns seen (from reading all 95 entries)
1. 60 of 95 misses come from one database (car_1); the sample covers only ~4 databases.
2. 11 misses were scoring artifacts: right rows, different column order. Comparer fixed to match official Spider (column permutations allowed).
3. Wrong-column errors (43): 20 column on wrong table, 14 invented join key cars_data.MakeId, 7 Country vs CountryName, 2 age vs pet_age.
4. String casing: 'Cat' vs 'cat', 'Europe', 'Volvo', 'Jetblue' (at least 9 misses).
5. Over-joining and wrong comparison logic (subqueries, EXCEPT, DISTINCT).
6. Some gold answers do not match the question wording (annotation noise).

## What each improvement targets
- Error-retry loop: the 46 execution errors (wrong column, ambiguous column, wrong table).
- Sample values per column in the prompt: string casing.
- Clearer schema summary with foreign keys: wrong table / invented join key.
- Few-shot examples: over-joining and comparison logic.

## Limitations
- Sample covers only ~4 databases; later versions use a fixed random sample across all dev databases.
- Laptop slept during the baseline run, so average latency is unreliable (p95 is fine).
- Spider gold answers sometimes disagree with the question wording.