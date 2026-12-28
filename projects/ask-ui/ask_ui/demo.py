"""A scripted agent with no LLM, so the whole loop can be tried and tested offline."""

import itertools
from collections.abc import AsyncIterator

from ask_ui.port import Event, TextEvent, TurnRunner, parse_action
from ask_ui.reply import split_reply

_FORM = """Which customer should I look up?

<a2ui>
surface("__SID__")
$/form/customer = ""
title = Text("Customer lookup")
field = TextField("Customer name", $/form/customer, "Enter the customer's name", "shortText", checks=?required("Please enter a customer name."))
label = Text("Look up customer")
submit = Button(label, "primary", Event("provide_customer_name", {customer_name: $/form/customer}), checks=?required($/form/customer, "Please enter a customer name."))
root = Card(Column([title, field, submit]))
</a2ui>"""


class DemoTurnRunner(TurnRunner):
    def __init__(self) -> None:
        self._form_ids = itertools.count(1)

    async def run_turn(
        self, session_id: str, message: str, renderer_capabilities: dict | None = None
    ) -> AsyncIterator[Event]:
        action = parse_action(message)
        if action is not None:
            name = action.get("context", {}).get("customer_name", "")
            yield TextEvent(f"Got it: {name}. (Demo agent, so no real lookup happened.)")
            return
        form = _FORM.replace("__SID__", f"customer-lookup-{next(self._form_ids)}")
        for event in split_reply(form):
            yield event
