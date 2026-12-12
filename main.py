import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=["server", "client"],
        nargs="?",
        default="client",
        help="Run as server or client (default: client)"
    )
    parser.add_argument(
        "address_or_port",
        nargs="?",
        default=None,
        help="Server port (default: 8765) or client host address "
             "(default: ws://localhost:8765)"
    )
    args = parser.parse_args()

    if args.mode == "server":
        try:
            port = int(args.address_or_port) if args.address_or_port is not None else 8765
        except ValueError:
            parser.error("Port must be an integer")

        from server.server import run_server
        run_server(port)
    else:
        import arcade
        from client.client import GameWindow
        import pyglet
        pyglet.options["dpi_scaling"] = "real"

        host_address = args.address_or_port or "ws://localhost:8765"

        GameWindow(host_address)
        arcade.run()