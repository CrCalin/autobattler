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
        print("Server")
    else:
        print("Client")