class RetryPolicy:

    def __init__(self, delays_seconds):
        self._delays = tuple(delays_seconds)

    @property
    def max_attempts(self):
        return len(self._delays) + 1

    def delay_after(self, attempt):
        if 1 <= attempt <= len(self._delays):
            return self._delays[attempt - 1]
        return None
