"""A scripted agent with no model, so the whole loop (page, relay, agent server) can be tried and tested offline.

It is a second adapter of the `Agent` port: the same server and the same AG-UI route serve it as serve `SanAgent`.
Start the server with `ASK_AGENT_DEMO=1` to use it.
"""

import itertools
from collections.abc import AsyncIterator

from ask_agent.port import Agent, Event, TextEvent, parse_action
from ask_agent.reply import split_reply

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


class DemoAgent(Agent):
    def __init__(self) -> None:
        self._form_ids = itertools.count(1)

    async def take_turn(
        self,
        session_id: str,
        message: str,
        renderer_capabilities: dict | None = None,
        answers: dict | None = None,
    ) -> AsyncIterator[Event]:
        action = parse_action(message)
        if action is not None:  # the click on the form's button comes back as the user's message
            name = action.get("context", {}).get("customer_name", "")
            yield TextEvent(f"Got it: {name}. (Demo agent, so no real lookup happened.)")
            return
        form = _FORM.replace("__SID__", f"customer-lookup-{next(self._form_ids)}")
        for event in split_reply(form):
            yield event
