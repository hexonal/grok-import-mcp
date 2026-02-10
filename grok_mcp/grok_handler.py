"""HTTP client for grok2api admin API."""

import os
import time

import httpx


class GrokHandler:
    """Wraps grok2api admin API calls for token management."""

    def __init__(self):
        self.base_url = os.environ.get("GROK_API_URL", "").rstrip("/")
        self.api_key = os.environ.get("GROK_API_KEY", "")
        self._client: httpx.Client | None = None

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=120)
        return self._client

    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    # ── Core API calls ────────────────────────────────────────────

    def get_tokens(self) -> dict:
        """GET /api/v1/admin/tokens → {pool_name: [token_info, ...]}"""
        resp = self._get_client().get(
            self._url("/api/v1/admin/tokens"),
            headers=self._headers(),
        )
        resp.raise_for_status()
        return resp.json()

    def save_tokens(self, data: dict) -> dict:
        """POST /api/v1/admin/tokens — full replace of all pools."""
        resp = self._get_client().post(
            self._url("/api/v1/admin/tokens"),
            headers=self._headers(),
            json=data,
        )
        resp.raise_for_status()
        return resp.json()

    def enable_nsfw(self, tokens: list[str] | None = None) -> dict:
        """POST /api/v1/admin/tokens/nsfw/enable.

        tokens=None or [] → enable for all tokens.
        """
        body: dict = {}
        if tokens:
            body["tokens"] = tokens
        resp = self._get_client().post(
            self._url("/api/v1/admin/tokens/nsfw/enable"),
            headers=self._headers(),
            json=body,
            timeout=300,
        )
        resp.raise_for_status()
        return resp.json()

    # ── Batch operations (read-modify-write) ──────────────────────

    def batch_add(self, tokens: list[str], pool_name: str = "ssoBasic") -> dict:
        """Add tokens to a pool, skipping duplicates.

        Returns {"added": N, "skipped": N}.
        """
        current = self.get_tokens()
        pool: list[dict] = current.get(pool_name, [])
        existing = {t["token"] for t in pool}

        added = 0
        skipped = 0
        now_ms = int(time.time() * 1000)

        for tok in tokens:
            tok = tok.strip()
            if not tok:
                continue
            if tok in existing:
                skipped += 1
                continue
            pool.append({
                "token": tok,
                "status": "active",
                "quota": 80,
                "created_at": now_ms,
                "tags": [],
                "note": "",
            })
            existing.add(tok)
            added += 1

        current[pool_name] = pool
        self.save_tokens(current)
        return {"added": added, "skipped": skipped}

    def batch_delete(self, tokens: list[str]) -> dict:
        """Remove tokens from all pools.

        Returns {"deleted": N, "not_found": N}.
        """
        to_remove = {t.strip() for t in tokens if t.strip()}
        current = self.get_tokens()

        found: set[str] = set()
        for pool_name, pool_list in current.items():
            before = len(pool_list)
            filtered = [t for t in pool_list if t["token"] not in to_remove]
            removed_in_pool = before - len(filtered)
            if removed_in_pool > 0:
                found.update(
                    t["token"] for t in pool_list if t["token"] in to_remove
                )
                current[pool_name] = filtered

        if found:
            self.save_tokens(current)

        return {
            "deleted": len(found),
            "not_found": len(to_remove - found),
        }
