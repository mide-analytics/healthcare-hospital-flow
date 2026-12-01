// fact_whatif - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_whatif.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"beds_released", Int64.Type}, {"month_start", type date}, {"site_id", type text}, {"t1_valid", type number}, {"t1_within_actual", type number}, {"t1_within_pred", type number}, {"t1_over12_actual", type number}, {"t1_over12_pred", type number}, {"occupied_bed_days", type number}, {"occupied_bed_days_pred", type number}, {"available_bed_days", type number}, {"handover_lost_hours_actual", type number}, {"handover_lost_hours_pred", type number}, {"t3n", type number}, {"t3w", type number}}, "en-US")
in
    Typed
