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
    args = parser.parse_args()

    if args.mode == "server":
        from server.server import run_server
        run_server()
    else:
        import arcade
        from client.client import GameWindow
        import pyglet
        pyglet.options["dpi_scaling"] = "real"
        
        GameWindow()
        arcade.run()