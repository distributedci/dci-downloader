import json
from unittest.mock import Mock

import pytest
from requests import Response

from dci_downloader import downloader


@pytest.mark.parametrize(
    "topic_name, image_config_only",
    [("RHOSO-18.0", False), ("RHOSO-18.0", True), ("OSP17.1", False)],
)
def test_downloads_image_metadata_for_the_component_topic(
    tmp_path, monkeypatch, capsys, topic_name, image_config_only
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
    responses = dict(image_files)
    if not image_config_only:
        responses["dci_files_list.json"] = json.dumps(inventory).encode()
        responses["metadata/composeinfo.json"] = compose_info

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
        "rhoso_image_config_only": image_config_only,
        "archs": ["x86_64"],
        "variants": [],
        "with_source": False,
        "with_debug": False,
        "package_filters": ["python3-openstackclient"],
        "registry": "mirror.test:5000",
    }
    topic = {"name": topic_name}
    component = {"id": "test-id", "name": "test-compose", "type": "compose"}
    topic_folder = tmp_path / topic_name
    compose = topic_folder / "compose"
    if image_config_only:
        compose.mkdir(parents=True)
        (compose / "existing.rpm").write_bytes(b"keep")

    downloader.download_component(options, topic, component)

    if image_config_only:
        assert (compose / "existing.rpm").read_bytes() == b"keep"
        assert not (compose / "metadata").exists()
    else:
        assert (compose / "metadata/composeinfo.json").read_bytes() == compose_info
    if is_rhoso:
        stdout = capsys.readouterr().out
        for path, content in rhoso_files.items():
            destination = topic_folder / path.split("/", 1)[1]
            assert destination.read_bytes() == content
            assert "> Done %s" % destination in stdout
            assert not (compose / path).exists()
        mirror.assert_not_called()
    else:
        assert (compose / "images_list.yaml").read_bytes() == osp_images
        mirror.assert_called_once_with("mirror.test:5000", topic, osp_images)
