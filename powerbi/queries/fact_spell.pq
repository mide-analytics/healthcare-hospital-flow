// fact_spell - Power Query M (DataFolder = folder holding the processed CSVs)
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_spell.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    BlanksToNull = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(BlanksToNull, {{"spell_id", Int64.Type}, {"site_id", type text}, {"admit_date", type date}, {"admit_hour", Int64.Type}, {"admission_method", type text}, {"age_band", type text}, {"specialty", type text}, {"nbh_code", type text}, {"discharge_date", type date}, {"is_discharged", Int64.Type}, {"los_days", type number}, {"los_7plus", Int64.Type}, {"los_21plus", Int64.Type}, {"is_zero_los", Int64.Type}, {"discharge_ready_date", type date}, {"drd_recorded", Int64.Type}, {"delay_days", Int64.Type}, {"is_delayed", Int64.Type}, {"delay_band", type text}, {"delay_band_order", Int64.Type}, {"discharge_pathway", type text}, {"discharged_before_noon", Int64.Type}, {"is_weekend_discharge", Int64.Type}, {"readmitted_30d", Int64.Type}}, "en-US")
in
    Typed
