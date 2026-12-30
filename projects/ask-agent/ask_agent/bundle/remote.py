"""What the MCP and the A2A loaders both need when they talk to a remote server."""

from collections.abc import Mapping

from ask_agent.bundle.profile import BundleError


def headers_from_env(who: str, header_vars: Mapping[str, str], env: Mapping[str, str]) -> dict[str, str]:
    """The request headers, read from the environment. A missing variable is named; a value is never printed.

    `who` names the entry in the message, such as "MCP server 'demo'"."""
    headers: dict[str, str] = {}
    for header, variable in header_vars.items():
        value = env.get(variable)
        if not value:
            raise BundleError(f"{who}: the environment variable {variable} is not set (it holds the {header} header)")
        headers[header] = value
    return headers


def cause(problem: BaseException) -> str:
    """The type of the error that really happened: a failed connection arrives wrapped in an ExceptionGroup."""
    while isinstance(problem, BaseExceptionGroup) and problem.exceptions:
        problem = problem.exceptions[0]
    return type(problem).__name__
