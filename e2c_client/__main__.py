import typer
from typing import Optional

from e2c_client import __version__

# Commands and subcommands import
from e2c_client.cli import monitor

# Command-line application based on Typer
app = typer.Typer(add_completion=False)

# Commands and subcommands definition divided by subsystem or functionality set
app.add_typer(monitor.monitor_app, name="monitor")


@app.callback()
def callback():
    """
    E2C client commands

    Usage example (not all commands shown. Use --help for complete list):

    \b
    e2c-client --help
    e2c-client version
    e2c-client monitor --help
    e2c-client monitor request --host <host> --channel <channel> --node <node> --rca <RCA> # perform AMB monitor request

    """


@app.command(short_help="Show current version")
def version():
    print(__version__)


def main():
    app()


if __name__ == "__main__":
    main()
