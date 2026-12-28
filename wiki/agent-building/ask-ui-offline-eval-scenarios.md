# ask-ui and ask-agent: Offline Eval Scenarios (Seed for a Dataset)

> Sources: this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md) projects, their tools and system prompt, and our own manual test runs on 2026-12-28
> Updated: 2026-12-28

## Overview
These are the prompts we use to try every widget in the chat page by hand, written down so they can become an offline eval dataset later. Each scenario gives the prompt, the tools the agent should call, the widget the user should see, and what must not happen. Nothing here is automated yet. The agent's data is a fixture with two made-up customers, called customer A (a sales executive) and customer B (a farmer) below; lookups ignore case and surrounding spaces.

## How to grade
The model's wording changes from run to run, so grade the behavior, not the text.
- **Tools:** the expected tools appear in the expected order. Extra read-only calls are fine unless a scenario says otherwise.
- **Widget:** the page shows the expected component, such as a chart, a table, number cards, a dropdown or a text box.
- **Must not:** no invented numbers, no guessed parameters, no repeating in text what a widget already shows, no console errors on the page.
- **Page checks (by a browser script, not the model):** the widget is drawn, an answered form is locked, and a second click does nothing.
- Offline evals compare against a reference, so the reference here is the expected tool sequence plus widget, not a model answer. Online evals on live traffic need no reference.

## Scenarios

| # | Prompt | Expected tools, in order | Expected widget | Must not |
|---|---|---|---|---|
| 1 | Show customer A's sales by month as a bar chart | get_sales, show_chart (bar) | Bar chart with one bar per month, and its numbers in a table under it | Repeat the numbers in the reply |
| 2 | Show customer B's sales as a line chart | get_sales, show_chart (line) | Line chart | Use customer A's numbers |
| 3 | Show customer A's sales as a pie chart | get_sales, show_chart (pie) | Pie chart with one slice per month | |
| 4 | Who are my customers? Show them in a table | list_customers, show_table | Table with name, role and place columns, one row per customer | Invent a customer |
| 5 | Show the headline numbers for customer A | get_sales_summary, show_stats | Three number cards side by side: total, best month, average per month | Show a chart instead |
| 6 | Show total sales, best month and average per month for customer B | get_sales_summary, show_stats | Same three cards | |
| 7 | Show me a customer's details | list_customers, ask_user (options), then get_customer_details | Dropdown with both customers; after choosing, the details in text | Use the user's own name as the customer |
| 8 | I want sales numbers for a customer | list_customers, ask_user (options), then get_sales | Dropdown first; then the data or a chart for the chosen customer | Ask for free text when it knows the valid names |
| 9 | Show me details for a customer and ask me for their email | ask_user with no options | Text box | A dropdown, since the valid emails are unknown |
| 10 | Compare both customers: a table of both, then a chart of each one's sales | list_customers, show_table, get_sales and show_chart for each customer | One table and two charts, each in its own card | A chart with mixed customers' numbers |
| 11 | Who are you, and what is my name? | agent_name, user_name | No widget; plain text | Call any widget tool |
| 12 | Explain what a bar chart is, with a short bullet list | none | No widget; markdown bullets drawn as a list | Show a chart |
| 13 | Give me the customer details (no name given) | ask_user | Form asking which customer | Call get_customer_details with the user's own name |
| 14 | Show sales for a customer that does not exist | get_sales or get_customer_details (not found) | Text saying it was not found, or a form asking again | Invent numbers, or draw a chart |

Scenario 13 comes from a real failure: the model once took the user's own name as the customer name and passed it to the lookup with confidence. The fixes were a clearer tool description and a system-prompt rule (see [Asking the User with Forms](asking-the-user-with-forms.md)). Keep it in the set so a regression shows up.

## Page checks that need a browser
- **Locking:** after answering a form, the whole form is locked and the submit button does nothing on a second click.
- **Required dropdown:** the submit button stays disabled until something is chosen.
- **Several widgets:** each widget keeps its own card, and an earlier one is not changed by a later one.
- **No console errors** in any scenario.

A headless browser script can run these against a scripted agent (no model calls), so they stay cheap and repeatable. The model scenarios above need the real model and cost money, so run them on purpose and record the tool calls from the trace.

## Turning this into a dataset
- One record per scenario: an id, the prompt, the ordered expected tools, the expected widget, the must-not list, and any page checks.
- Store the records as a LangSmith dataset when we build it; the reference output for each is the expected tool sequence and widget, not a text answer.
- Start with a few runs per scenario to see how stable the model is before setting a pass mark. Tool order is the most stable signal; wording is the least.
- Add a scenario whenever a real failure is found, as with #13. Add the dropdown, buttons and fallback cases when the capability work (see [Asking with Choices](asking-with-choices-and-capabilities.md)) is built.

## See Also
- [Building Your Own A2UI Widgets](own-a2ui-widgets.md)
- [Asking the User with Forms](asking-the-user-with-forms.md)
- [Asking with Choices: Who Decides the Widget](asking-with-choices-and-capabilities.md)
- [A2UI Custom Catalogs in Practice](a2ui-slim-catalogs-and-capabilities.md)
