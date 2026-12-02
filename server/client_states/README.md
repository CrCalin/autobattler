# Client States

Yes, this is a finite state machine. Starts at [connected](./connected.py), moves to [authenticated](./authenticated.py) after login, and to [in match](./in_match.py) after matchmaking.

After a match, the client goes back to authenticated.
