import typer
from typing import Optional

from e2c_client import E2CClient

monitor_app = typer.Typer(short_help="E2C monitoring related commands")


@monitor_app.callback()
def monitor_app_callback():
    """
    Perform monitoring requests for E2C-controlled devices.

    Usage:

    \b
    e2c-client monitor --help
    e2c-client monitor request <host> <channel> <node> <RCA>
    """


@monitor_app.command("request", short_help="Perform AMB monitor request")
def request(
    host: Optional[str] = typer.Option(None, help="E2C hostname or IP address"),
    port: Optional[int] = typer.Option(2000, help="E2C socket server port"),
    channel: Optional[int] = typer.Option(None, help="LRU channel number"),
    node: Optional[int] = typer.Option(None, help="LRU node address"),
    rca: Optional[int] = typer.Option(None, help="Monitor request RCA"),
):
    try:
        client = E2CClient(host)
        error, data = client.send_request(
            resource_id=0, bus_id=channel, node_id=node, can_addr=rca, mode=0, data=b""
        )
        print(f"Error: {error}")
        print("Data: ")
        print(", ".join(hex(b) for b in data))
    except Exception as e:
        print(f"Error: {str(e)}")
