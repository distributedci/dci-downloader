from dci_downloader.api import get_base_url


# gvincent: test fragile, testing implementation details
def test_get_base_url():
    component = {"id": "c1"}
    topic_info = {"api_url": "https://api.distributed-ci.io"}
    assert (
        get_base_url(topic_info, component)
        == "https://api.distributed-ci.io/api/v1/components/c1/files"
    )
