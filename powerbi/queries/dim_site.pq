// dim_site - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_site.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"site_id", type text}, {"site_name", type text}, {"site_short", type text}, {"site_role", type text}, {"latitude", type number}, {"longitude", type number}, {"core_ga_beds", Int64.Type}, {"site_order", Int64.Type}}, "en-US")
in
    Typed
