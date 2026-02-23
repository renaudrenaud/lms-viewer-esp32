import urequests
import ujson as json
import gc


class LMSClient:
    def __init__(self, host, port=9000):
        self.host = host
        self.port = port
        self._url = "http://{}:{}/jsonrpc.js".format(host, port)

    def get_version(self):
        """Query LMS version. Returns version string or None on failure."""
        resp = None
        try:
            body = json.dumps({
                "id": 1,
                "method": "slim.request",
                "params": ["", ["version", "?"]]
            })
            resp = urequests.post(self._url, data=body,
                                  headers={"Content-Type": "application/json"})
            if resp.status_code == 200:
                data = resp.json()
                return data.get("result", {}).get("_version")
            else:
                print("LMS version query failed:", resp.status_code)
                return None
        except Exception as e:
            print("LMS get_version error:", e)
            return None
        finally:
            if resp:
                resp.close()
            gc.collect()

    def ping(self):
        """Return True if LMS server responds."""
        return self.get_version() is not None

    def get_players(self):
        """Return list of connected players as [{name, id, ip}], or [] on failure."""
        resp = None
        try:
            body = json.dumps({
                "id": 1,
                "method": "slim.request",
                "params": ["", ["players", "0", "100"]],
            })
            resp = urequests.post(self._url, data=body,
                                  headers={"Content-Type": "application/json"})
            if resp.status_code != 200:
                print("LMS get_players failed:", resp.status_code)
                return []
            data = resp.json()
            players = data.get("result", {}).get("players_loop", [])
            result = []
            for p in players:
                ip_port = p.get("ip", "")
                ip = ip_port.split(":")[0] if ":" in ip_port else ip_port
                result.append({
                    "name": p.get("name", "?"),
                    "id": p.get("playerid", ""),
                    "ip": ip,
                    "power": int(p.get("power", 0)),
                    "isplaying": int(p.get("isplaying", 0)),
                })
            return result
        except Exception as e:
            print("LMS get_players error:", e)
            return []
        finally:
            if resp:
                resp.close()
            gc.collect()

    def get_player_status(self, player_id):
        """Return now-playing status for player_id, or None on failure.

        Returns dict with: mode, title, artist, album, time, duration, track_num, track_total.
        """
        resp = None
        try:
            body = json.dumps({
                "id": 1,
                "method": "slim.request",
                "params": [player_id, ["status", "-", "1", "tags:ald"]],
            })
            resp = urequests.post(self._url, data=body,
                                  headers={"Content-Type": "application/json"})
            if resp.status_code != 200:
                print("LMS get_player_status failed:", resp.status_code)
                return None
            data = resp.json()
            result = data.get("result", {})
            playlist = result.get("playlist_loop", [])
            track = playlist[0] if playlist else {}
            return {
                "mode": result.get("mode", "stop"),
                "title": track.get("title") or "",
                "artist": track.get("artist") or "",
                "album": track.get("album") or "",
                "time": result.get("time") or 0,
                "duration": track.get("duration") or 0,
                "track_num": track.get("track_num") or track.get("tracknumber") or "",
                "track_total": track.get("track_total") or track.get("tracks") or "",
            }
        except Exception as e:
            print("LMS get_player_status error:", e)
            return None
        finally:
            if resp:
                resp.close()
            gc.collect()
