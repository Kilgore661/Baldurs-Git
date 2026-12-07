USE baldurs_git;

SET @run_id = (SELECT MAX(run_id) FROM community_reports);

WITH wanted AS (
    SELECT 'Nothic Eye' AS ingredient
    UNION ALL SELECT 'Weavemoss'
)
SELECT w.ingredient, v.display_name AS vendor_name, v.vendor_ordinal, v.template_guid, o.quantity
FROM wanted AS w
LEFT JOIN item_observations AS o ON o.run_id = @run_id
    AND o.scope = 'vendor_stock' AND o.display_name = w.ingredient
LEFT JOIN reported_vendors AS v USING (run_id, vendor_ordinal)
ORDER BY w.ingredient, v.vendor_ordinal;
