<!-- PROJECT-CONTEXT:START -->
<!-- discovery-metadata: cs=0 xaml=2 deps=2 -->
# SablonFaza2CS — Project Context

> Discovery snapshot of the university template before procurement development.

## Overview

| Property | Value |
|---|---|
| Name | SablonFaza2CS |
| Type | Process |
| Target | Portable, net10.0 |
| Expressions | CSharp |
| Manifest | Schema 4.1, Studio 26.10.0.0, project version 1.0.0 |
| Runtime | Unattended, no required user interaction or persistence |

## Dependencies

| Package | Pinned version | Use |
|---|---|---|
| UiPath.System.Activities | 26.10.0 | Workflow invocation, control flow, logging |
| UiPath.WebAPI.Activities | 2.5.2 | HTTP requests |

## Structure and entry point

- The project root contains `project.json`, `project.uiproj`, two XAML sequences and the template README.
- No coded workflows, source helpers or registered test cases at discovery.
- `Main.xaml` has one string input, `in_BaseUrl`, and no outputs.
- `HubRequest.xaml` is the shared HTTP workflow. Its input and output contracts are documented in the template README.

## Workflow conventions

- Each XAML file has a PascalCase class matching the filename stem. Locals use camelCase. Arguments use `in_` and `out_`.
- Expressions use typed `CSharpValue` and `CSharpReference` elements. The `jn` prefix maps to Newtonsoft.Json.Linq.
- Main trims the run URL, invokes HubRequest for context and configuration, and throws for non-200 responses.
- HubRequest wraps NetHttpRequest in TryCatch and InterruptibleWhile. The attempt counter and 429 wait counter are independent.
- Network exceptions set status to zero. The template returns the final status and failure flag without per-attempt history.
- HubRequest uses DateParseHandling.None and FloatParseHandling.Decimal for JSON. LogMessage activities report startup, context and retries.

## Expression examples

```csharp
in_BaseUrl.Trim().TrimEnd('/')
DateTime.ParseExact(businessDate, "yyyy-MM-dd", CultureInfo.InvariantCulture)
```
<!-- PROJECT-CONTEXT:END -->
