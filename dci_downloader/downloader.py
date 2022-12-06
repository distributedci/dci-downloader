#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os

from dci_downloader.api import (
    get_files_list,
    download_files,
    is_component_on_s3,
    build_s3_context,
    build_repo_context,
)
from dci_downloader.containers import mirror_container_images
from dci_downloader.stats import check_download_folder_size
from dci_downloader.filters import filter_files_list
from dci_downloader.files_list import get_files_to_download, get_files_to_remove
from dci_downloader.fs import (
    mkdir_p,
    delete_all_symlink_in_path,
    recreate_symlinks,
    get_component_folder,
)


def clean_download_folder(files_list, download_folder):
    print("Verifying local mirror, this may take some time")
    if not os.path.isdir(download_folder):
        mkdir_p(download_folder)

    for file in get_files_to_remove(files_list, download_folder):
        print("Remove file %s" % file)
        os.remove(file)

    delete_all_symlink_in_path(download_folder)


def download_component(topic_info, topic, component):
    print("Download component %s" % component["name"])
    remoteci_context = build_s3_context(
        component_id=component["id"],
        cs_url=topic_info["cs_url"],
        client_id=topic_info["client_id"],
        api_secret=topic_info["api_secret"],
    )
    repo_context = build_repo_context(
        product_id=topic["product_id"],
        topic_id=topic["id"],
        component_id=component["id"],
        repo_url=topic_info["repo_url"],
        cert=topic_info["dci_cert_file"],
        key=topic_info["dci_key_file"],
    )
    context = remoteci_context if is_component_on_s3(remoteci_context) else repo_context
    if isinstance(remoteci_context, "S3Context"):
        print("Getting component files from API+S3")
    else:
        print("Getting component files from legacy repository")

    files_list = get_files_list(context)
    if component["type"].lower() == "compose":
        files_list = filter_files_list(topic_info, files_list)
    download_folder = get_component_folder(topic_info, topic, component)
    clean_download_folder(files_list, download_folder)
    files_to_download = get_files_to_download(download_folder, files_list)
    check_download_folder_size(files_to_download, download_folder)
    download_files(context, files_to_download["files"])
    recreate_symlinks(files_list["symlinks"], download_folder)
    if topic_info.get("registry", None):
        mirror_container_images(context, topic_info["registry"], topic)
