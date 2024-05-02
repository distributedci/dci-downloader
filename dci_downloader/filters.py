#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os
import fnmatch


def _get_patterns(filters):
    variants = filters["variants"]
    archs = filters["archs"]
    with_debug = filters["with_debug"]
    with_source = filters["with_source"]
    variant_arch_patterns = []
    if with_source:
        variant_arch_patterns.append("*/source/tree/*")
    archs = archs if archs else ["x86_64"]
    variants = variants if variants else [{"name": "*", "with_iso": False}]
    for variant in variants:
        variant_name = variant["name"]
        with_iso = variant["with_iso"]
        for arch in archs:
            variant_arch_patterns.append("%s/%s/os/*" % (variant_name, arch))
            if with_debug:
                variant_arch_patterns.append("%s/%s/debug/*" % (variant_name, arch))
            if with_iso:
                variant_arch_patterns.append("%s/%s/iso/*" % (variant_name, arch))
    patterns = []
    for pattern in variant_arch_patterns:
        package_filters = filters["package_filters"]
        if package_filters:
            for package_filter in package_filters:
                patterns.append("%s/%s*" % (pattern, package_filter))
        else:
            patterns.append(pattern)
    patterns.append("metadata/*")
    return patterns


def _match_pattern(path, patterns):
    for pattern in patterns:
        if fnmatch.fnmatch(path, pattern):
            return True
    return False


def filter_files_list(topic_info, files_list):
    if topic_info["download_everything"]:
        return files_list
    new_files_list = {"directories": [], "files": [], "symlinks": []}
    patterns = _get_patterns(topic_info)
    for file in files_list["files"]:
        if not file["path"]:
            new_files_list["files"].append(file)
            continue
        file_path_and_name = os.path.join(file["path"], file["name"])
        if _match_pattern(file_path_and_name, patterns):
            new_files_list["files"].append(file)
    return new_files_list
