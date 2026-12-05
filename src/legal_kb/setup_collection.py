import os

from .infrai_client import InfraiClient


def main() -> None:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("Set INFRAI_API_KEY before setup")
    client = InfraiClient(api_key=key, base_url="https://api.infrai.cc/v1")
    client.create_collection(collection="legal-matters", dimension=1536)
    print("legal-matters collection is ready")


if __name__ == "__main__":
    main()

