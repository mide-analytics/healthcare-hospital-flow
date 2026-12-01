// Beds Released - helper table
let
    Source = Table.FromList(List.Transform({0..12}, each _ * 10), Splitter.SplitByNothing(), {"Beds Released"}),
    Typed = Table.TransformColumnTypes(Source, {{"Beds Released", Int64.Type}})
in
    Typed
