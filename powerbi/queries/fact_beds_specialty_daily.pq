// fact_beds_specialty_daily - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_beds_specialty_daily.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"date", type date}, {"site_id", type text}, {"specialty", type text}, {"ward_beds", Int64.Type}, {"occupied_beds", Int64.Type}, {"nctr_patients", Int64.Type}}, "en-US")
in
    Typed
