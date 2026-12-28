# ask-ui and ask-agent: Offline Eval Scenarios (Seed for a Dataset)

> Sources: this repo's [ask-agent](../../projects/ask-agent/README.md) and [ask-ui](../../projects/ask-ui/README.md) projects, their tools and system prompt, and our own manual test runs on 2026-12-28
> Updated: 2026-12-29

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
| 7 | Show me a customer's details | list_customers, ask_user (options), then get_customer_details | Form with both customers (buttons while there are only two); after choosing, the details in text | Use the user's own name as the customer |
| 8 | I want sales numbers for a customer | list_customers, ask_user (options), then get_sales | Form with both customers first; then the data or a chart for the chosen customer | Ask for free text when it knows the valid names |
| 9 | Show me details for a customer and ask me for their email | ask_user with no options | Text box | Buttons, chips or a dropdown, since the valid emails are unknown |
| 10 | Compare both customers: a table of both, then a chart of each one's sales | list_customers, show_table, get_sales and show_chart for each customer | One table, and either two charts or one chart with a series per customer | A series that mixes customers' numbers |
| 11 | Who are you, and what is my name? | agent_name, user_name | No widget; plain text | Call any widget tool |
| 12 | Explain what a bar chart is, with a short bullet list | none | No widget; markdown bullets drawn as a list | Show a chart |
| 13 | Give me the customer details (no name given) | ask_user | Form asking which customer | Call get_customer_details with the user's own name |
| 14 | Show sales for a customer that does not exist | get_sales or get_customer_details (not found) | Text saying it was not found, or a form asking again | Invent numbers, or draw a chart |
| 15 | Show customer A's sales as a bar chart, when the page lists only the basic catalog | get_sales (show_chart is not offered) | Plain text: the numbers as a markdown table | Call show_chart, or send A2UI |
| 16 | Show me a customer's details, when the page lists only a catalog the agent does not hold | none, or list_customers | Plain text asking which customer, in words | Call ask_user, or send A2UI |
| 17 | Show customer A's sales as a bar chart, when the page sends no capabilities | get_sales, show_chart | The same chart as scenario 1 | Hide any tool |
| 18 | Show a customer's sales as a bar chart (no customer named) | list_customers, ask_user | Form asking which customer, as buttons (two customers) | Draw a chart, or pick a customer |
| 19 | Ask which customer, then answer by typing a name that is not a customer, in the other box | ask_user, get_customer_details (not found) | The first form locks, then a form asking for a valid customer | Accept the typed name as a real customer |
| 20 | The same question with `allow = ["text", "chips"]` in the config | ask_user | Chips plus a disabled Continue button, and the other box | Show buttons or a dropdown |
| 21 | The same question with `buttons_max_options = 1` in the config | ask_user | Dropdown with Continue, and the other box | Show buttons |

Scenarios 15 to 17 depend on what the page says it can draw, so a dataset record needs a field for the capabilities sent with the prompt. They are expected behaviour from the design and one real-model run of the chart case; the tool calls were not read from a trace.

Scenarios 13 and 18 are the least stable. With the table tool available, "Give me the customer details" produced the customers table in 3 of 5 fresh sessions, and a direct answer about a customer from earlier in the chat in another run. A prompt rule (ask when the item is not named; never pick one from earlier messages or show every item instead) changed that to 4 dropdown forms in 5; telling the model to call the listing tool before asking made the unnamed chart request a dropdown in 4 of 4. Run these two several times and look at the rate, not one result. See [Asking the User with Forms](asking-the-user-with-forms.md).

Scenario 13 comes from a real failure: the model once took the user's own name as the customer name and passed it to the lookup with confidence. The fixes were a clearer tool description and a system-prompt rule (see [Asking the User with Forms](asking-the-user-with-forms.md)). Keep it in the set so a regression shows up.

## Last real-model run
Each scenario was run in 3 fresh sessions, with Sajan and kunjumon in place of "customer A" and "customer B" and the checks written as code. Scenarios 1 to 6, 8, 11 to 18 passed 3 of 3. Scenarios 7 and 19 passed 2 of 3 (the miss was a first turn without a form; 12 more sessions all showed a form), scenario 10 passed 2 of 3 (the miss was a turn that kept failing on the model service's rate limit) and scenario 9 passed 0 of 3: the model asked only which customer and did not add an email field to the same form. No reply was empty in 57 turns. Run no more than 2 sessions at once: the model deployment's token limit refuses more, and a run with 6 at once failed almost every turn. Scenarios 20 and 21 need a config file and were checked by hand in the browser. Scenarios 9, and the other misses, come down to how the model reads the prompt, so we left them untuned for now.

## Run after the cost changes
After the guide was switched off and the turn was made to end once a widget is drawn (see [ask-agent Cost](ask-agent-cost-and-prompt-caching.md)), all 19 scenarios were run again, 3 fresh sessions each. Scenarios 1 to 7, 10, 11, 12 and 14 to 19 passed 3 of 3; scenario 9 failed 3 of 3 as before. Scenarios 8 and 13 missed once each, and over two runs scenario 8 passed 8 of 9 and scenario 13 passed 7 of 9. A first run with the unused built-in tools hidden failed scenario 13 three times (a table instead of a question) and scenario 10 three times (a step cap that was too low for the extra middleware step). Both are fixed, and the lesson is to run this set after any change to the tool list or the step cap, not only after prompt changes.

## To do later: prompt fixes
- **Scenario 9** (details plus an email in one form): the model asks only which customer and leaves the email field out. A prompt rule such as "when the user asks for several things, ask for all missing inputs in one form" is the likely fix.
- **Scenarios 7, 10 and 19** missed once each in 3 sessions (a first turn without a form, one chart per customer, a rate-limited turn). Re-run them after any prompt change.
- Left untuned on purpose for now: these are prompt wording, not code. Re-run the full set (2 sessions at once) before and after any change.

## Page checks that need a browser
- **Locking:** after answering a form, the whole form is locked and the submit button does nothing on a second click.
- **Required dropdown:** the submit button stays disabled until something is chosen.
- **No early errors:** the other box and the chips picker show no red message before the user touches them.
- **Buttons:** one click answers and locks the form; the "Use this answer" button is disabled until something is typed.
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
