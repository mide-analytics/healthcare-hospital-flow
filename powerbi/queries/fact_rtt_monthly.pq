// fact_rtt_monthly - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_rtt_monthly.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"month_start", type date}, {"treatment_function", type text}, {"incomplete_pathways", Int64.Type}, {"within_18_weeks", Int64.Type}, {"over_52_weeks", Int64.Type}, {"over_65_weeks", Int64.Type}, {"over_78_weeks", Int64.Type}, {"clock_starts", Int64.Type}, {"clock_stops", Int64.Type}}, "en-US")
in
    Typed
