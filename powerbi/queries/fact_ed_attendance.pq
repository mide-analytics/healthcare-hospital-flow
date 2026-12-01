// fact_ed_attendance - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_ed_attendance.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"attendance_id", Int64.Type}, {"arrival_date", type date}, {"arrival_hour", Int64.Type}, {"dept_id", type text}, {"age_band", type text}, {"triage_category", Int64.Type}, {"arrival_mode", type text}, {"disposition", type text}, {"nbh_code", type text}, {"minutes_in_dept", Int64.Type}, {"time_valid", Int64.Type}, {"within_4h", Int64.Type}, {"over_12h", Int64.Type}, {"time_band_id", Int64.Type}, {"dta_wait_min", Int64.Type}, {"dta_over_12h", Int64.Type}, {"handover_min", type number}, {"handover_valid", Int64.Type}, {"handover_band_id", Int64.Type}, {"handover_lost_min", type number}}, "en-US")
in
    Typed
