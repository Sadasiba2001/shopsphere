import requests


class FakeResponse:

    def __init__(self, body, status_code=200):
        self._body = body
        self.status_code = status_code

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


def _id_key(entry_id):
    milliseconds, sequence = entry_id.split("-")
    return int(milliseconds), int(sequence)


class FakeUpstash:

    def __init__(self):
        self.now_ms = 1_000_000
        self.unavailable = False
        self.fail_commands = set()
        self.requests = []
        self.strings = {}
        self.streams = {}
        self.groups = {}
        self.sorted_sets = {}
        self._sequence = 0

    def advance(self, seconds):
        self.now_ms += int(seconds * 1000)

    def commands_sent(self, name):
        return [command for command in self.requests if command[0] == name]

    def post(self, url, json=None, headers=None, timeout=None):
        if self.unavailable:
            raise requests.ConnectionError("fake upstash is down")
        self.last_headers = headers
        self.last_timeout = timeout
        if url.endswith("/pipeline") or url.endswith("/multi-exec"):
            if url.endswith("/multi-exec") and any(str(command[0]).upper() in self.fail_commands for command in json):
                raise requests.Timeout("fake timeout")
            return FakeResponse([self._run(command) for command in json])
        body = self._run(json)
        return FakeResponse(body, 400 if "error" in body else 200)

    def _run(self, command):
        self.requests.append(command)
        name = str(command[0]).upper()
        if name in self.fail_commands:
            raise requests.Timeout("fake timeout")
        handler = getattr(self, f"_cmd_{name.lower()}", None)
        if handler is None:
            return {"error": f"ERR unknown command '{name}'"}
        try:
            return {"result": handler(*command[1:])}
        except ValueError as error:
            return {"error": str(error)}

    def _cmd_exists(self, key):
        return int(key in self.strings)

    def _cmd_set(self, key, value, *options):
        self.strings[key] = value
        return "OK"

    def _cmd_del(self, key):
        return int(self.strings.pop(key, None) is not None)

    def _cmd_xgroup(self, action, key, group, start, *options):
        groups = self.groups.setdefault(key, {})
        if group in groups:
            raise ValueError("BUSYGROUP Consumer Group name already exists")
        self.streams.setdefault(key, [])
        groups[group] = {"last": "0-0", "pending": {}}
        return "OK"

    def _cmd_xadd(self, key, entry_id, *fields):
        self._sequence += 1
        new_id = f"{self.now_ms}-{self._sequence}"
        self.streams.setdefault(key, []).append((new_id, [str(item) for item in fields]))
        return new_id

    def _cmd_xreadgroup(self, _group_word, group, consumer, _count_word, count, _streams_word, key, _start):
        state = self._group(key, group)
        fresh = [entry for entry in self.streams.get(key, []) if _id_key(entry[0]) > _id_key(state["last"])]
        fresh = fresh[:int(count)]
        if not fresh:
            return None
        state["last"] = fresh[-1][0]
        for entry_id, _ in fresh:
            state["pending"][entry_id] = [consumer, self.now_ms]
        return [[key, [[entry_id, list(fields)] for entry_id, fields in fresh]]]

    def _cmd_xautoclaim(self, key, group, consumer, min_idle, _start, _count_word, count):
        state = self._group(key, group)
        entries = dict(self.streams.get(key, []))
        claimed = []
        for entry_id in sorted(state["pending"], key=_id_key):
            owner = state["pending"][entry_id]
            if self.now_ms - owner[1] >= int(min_idle) and entry_id in entries and len(claimed) < int(count):
                state["pending"][entry_id] = [consumer, self.now_ms]
                claimed.append([entry_id, list(entries[entry_id])])
        return ["0-0", claimed, []]

    def _cmd_xack(self, key, group, entry_id):
        return int(self._group(key, group)["pending"].pop(entry_id, None) is not None)

    def _cmd_xdel(self, key, entry_id):
        entries = self.streams.get(key, [])
        remaining = [entry for entry in entries if entry[0] != entry_id]
        self.streams[key] = remaining
        return len(entries) - len(remaining)

    def _cmd_xlen(self, key):
        return len(self.streams.get(key, []))

    def _cmd_xpending(self, key, group):
        pending = self._group(key, group)["pending"]
        return [len(pending), None, None, None]

    def _cmd_xrange(self, key, _start, _end, _count_word, count):
        return [[entry_id, list(fields)] for entry_id, fields in self.streams.get(key, [])[:int(count)]]

    def _cmd_zadd(self, key, score, member):
        self.sorted_sets.setdefault(key, {})[member] = int(score)
        return 1

    def _cmd_zrangebyscore(self, key, _minimum, maximum, _limit_word, offset, count):
        members = sorted(self.sorted_sets.get(key, {}).items(), key=lambda item: item[1])
        due = [member for member, score in members if score <= int(maximum)]
        return due[int(offset):int(offset) + int(count)]

    def _cmd_zrem(self, key, member):
        return int(self.sorted_sets.get(key, {}).pop(member, None) is not None)

    def _cmd_zcard(self, key):
        return len(self.sorted_sets.get(key, {}))

    def _group(self, key, group):
        try:
            return self.groups[key][group]
        except KeyError:
            raise ValueError("NOGROUP No such key or consumer group") from None
