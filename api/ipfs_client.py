import httpx

async def store_on_ipfs(data: str, api_url: str = "http://ipfs:5001/api/v0/add") -> str:
    """Envoie un JSON sur IPFS et retourne le CID (hash)."""
    files = {'file': ('evidence.json', data.encode('utf-8'))}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(api_url, files=files)
        resp.raise_for_status()
        return resp.json()["Hash"]
