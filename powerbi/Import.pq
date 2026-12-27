// Create a text parameter named ExportFolder pointing to outputs/bi.
// Create a blank query named ReadCsv and paste this expression.
(name as text, types as list) as table =>
let
    Raw = Csv.Document(File.Contents(ExportFolder & "/" & name & ".csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, types, "en-US"),
    MonthDate = if Table.HasColumns(Typed,"Month")
        then Table.TransformColumns(Typed, {{"Month", each Date.FromText(_ & "-01"), type date}})
        else Typed
in
    MonthDate
