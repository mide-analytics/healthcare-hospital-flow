// dim_neighbourhood - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_neighbourhood.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"nbh_code", type text}, {"neighbourhood", type text}, {"home_site", type text}, {"latitude", type number}, {"longitude", type number}, {"population", Int64.Type}, {"imd_decile", Int64.Type}, {"settlement", type text}, {"imd_quintile", type text}, {"imd_quintile_order", Int64.Type}, {"core20", type text}}, "en-US")
in
    Typed
