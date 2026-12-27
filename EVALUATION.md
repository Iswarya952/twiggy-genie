# Twiggy Genie – Evaluation Report

## 1. Overview

Twiggy Genie was evaluated using sample natural-language food ordering intents from the project dataset.

The evaluation focuses on runtime completion, tool execution, and response latency.

## 2. Evaluation Results

A total of 25 sample intents were executed in two batches.

| Metric | Result |
|---|---:|
| Total intents executed | 25 |
| Runtime completions | 25 |
| Runtime errors | 0 |
| Average tool calls | 5.16 |
| Average latency | 45.26 seconds |

### Batch Results

| Batch | Intents | Runtime errors | Average tool calls | Average latency |
|---|---:|---:|---:|---:|
| Batch 1 | 10 | 0 | 5.50 | 49.30 sec |
| Batch 2 | 15 | 0 | 4.93 | 42.57 sec |

## 3. Evaluation Scope

The evaluation exercised natural-language food ordering workflows, including restaurant discovery, menu lookup, cart operations, order preview, and order placement.

## 4. Limitations

- Runtime completion does not necessarily mean the user's task was completed correctly.
- Task success rate and constraint violation rate were not independently measured.
- Average latency includes multiple tool interactions and may vary with model/API availability.
- Cost per request was not measured.
- The evaluation covered 25 sample intents, not all possible user requests.

## 5. Conclusion

All 25 executed sample intents completed without runtime errors in the recorded evaluation runs. Further testing is required to measure task correctness, dietary and allergen constraint adherence, budget handling, and production reliability.