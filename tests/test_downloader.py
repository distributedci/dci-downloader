import json
from unittest.mock import Mock

import pytest
from requests import Response

from dci_downloader import downloader


@pytest.mark.parametrize("topic_name", ["RHOSO-18.0", "OSP17.1"])
def test_downloads_image_metadata_for_the_component_topic(
    tmp_path, monkeypatch, topic_name
):
    compose_info = b'{"compose": {}}'
    inventory = {
        "files": [{"path": "metadata", "name": "composeinfo.json", "size": len(compose_info)}],
        "directories": [],
        "symlinks": [],
    }
    rhoso_files = {
        "rhoso/images.json": b'{"catalogs": {}}',
        "rhoso/image-digest-mirror-set.yaml": b"kind: ImageDigestMirrorSet\n",
    }
    osp_images = b"- registry.test/osp/image:tag\n"
    is_rhoso = topic_name.startswith("RHOSO-")
    image_files = rhoso_files if is_rhoso else {"images_list.yaml": osp_images}
    responses = {
        "dci_files_list.json": json.dumps(inventory).encode(),
        "metadata/composeinfo.json": compose_info,
        **image_files,
    }

    def get(path):
        response = Response()
        response.status_code = 200
        response._content = responses[path]
        response._content_consumed = True
        return response

    context = Mock()
    context.get.side_effect = get
    monkeypatch.setattr(downloader, "build_s3_context", lambda **kwargs: context)
    mirror = Mock()
    monkeypatch.setattr(downloader, "mirror_container_images", mirror)
    options = {
        "download_folder": str(tmp_path),
        "cs_url": "https://dci.test",
        "client_id": "test",
        "api_secret": "test",
        "download_everything": False,
        "archs": ["x86_64"],
        "variants": [],
        "with_source": False,
        "with_debug": False,
        "package_filters": ["python3-openstackclient"],
        "registry": "mirror.test:5000",
    }
    topic = {"name": topic_name}
    component = {"id": "test-id", "name": "test-compose", "type": "compose"}

    downloader.download_component(options, topic, component)

    topic_folder = tmp_path / topic_name
    compose = topic_folder / "compose"
    assert (compose / "metadata/composeinfo.json").read_bytes() == compose_info
    if is_rhoso:
        for path, content in rhoso_files.items():
            assert (topic_folder / path.split("/", 1)[1]).read_bytes() == content
            assert not (compose / path).exists()
        mirror.assert_not_called()
    else:
        assert (compose / "images_list.yaml").read_bytes() == osp_images
        mirror.assert_called_once_with("mirror.test:5000", topic, osp_images)
