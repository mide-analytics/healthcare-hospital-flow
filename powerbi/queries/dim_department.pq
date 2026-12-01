// dim_department - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_department.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"dept_id", type text}, {"dept_name", type text}, {"site_id", type text}, {"dept_type", type text}, {"opening_hours", type text}, {"dept_short", type text}, {"dept_type_order", Int64.Type}, {"dept_order", Int64.Type}}, "en-US")
in
    Typed
