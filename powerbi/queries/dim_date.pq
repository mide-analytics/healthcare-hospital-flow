// dim_date - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"date", type date}, {"fy_start_year", Int64.Type}, {"financial_year", type text}, {"fy_month_num", Int64.Type}, {"fy_quarter", type text}, {"fy_year_quarter", type text}, {"month_start", type date}, {"year_month", type text}, {"month_label", type text}, {"month_name", type text}, {"year", Int64.Type}, {"week_start", type date}, {"day_of_week", type text}, {"day_of_week_num", Int64.Type}, {"is_bank_holiday", Int64.Type}, {"is_weekend", Int64.Type}, {"is_working_day", Int64.Type}, {"season", type text}, {"hub_period", type text}, {"hub_period_order", Int64.Type}, {"month_index", Int64.Type}}, "en-US")
in
    Typed
