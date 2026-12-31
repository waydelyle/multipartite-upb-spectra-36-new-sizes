#!/usr/bin/env python3
"""Shared strict I/O, path, JSON, PNG, and release integrity guards.

Standard-library core with optional Pillow deep image validation.
"""
import sys
sys.dont_write_bytecode = True

import csv
import hashlib
import io
import json
import math
import os
import re
import secrets
import stat
import struct
import unicodedata
import zlib


CANONICAL_SPECTRUM_PNG_SHA256 = (
    "6bfa9f2cc43f65fc764d4647704b3f51af2743d3e89f4587bf19f1f1f65668e9"
)
MAX_PNG_BYTES = 150 * 1024
DEFAULT_MAX_FILE_BYTES = 32 * 1024 * 1024

FORBIDDEN_TEXT_CHARS = frozenset((
    "\ufeff",
    "\x00",
    "\r",
    "\x0b",
    "\x0c",
    "\x1c",
    "\x1d",
    "\x1e",
    "\x85",
    "\u2028",
    "\u2029",
))

EXPECTED_ORCID = "0009-0002-3379-4540"
EXPECTED_CREATOR_NAME = "Lyle, Wayde"

_ORCID_RE = re.compile(r"^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$", re.ASCII)
_VERSION_RE = re.compile(r"^v?[0-9]+\.[0-9]+\.[0-9]+$", re.ASCII)
_SHA256_LINE_RE = re.compile(r"^([0-9a-f]{64})  ([^\x00\r\n]+)$", re.ASCII)
_SHA1_HEX_RE = re.compile(r"^[0-9a-f]{40}$", re.ASCII)
_GIT_OBJ_DIR_RE = re.compile(r"^[0-9a-f]{2}$", re.ASCII)
_GIT_OBJ_FILE_RE = re.compile(r"^[0-9a-f]{38}$", re.ASCII)
_GIT_PACK_FILE_RE = re.compile(
    r"^(pack-[0-9a-f]{40}\.(pack|idx|rev|bitmap|mtimes)|multi-pack-index)$",
    re.ASCII,
)
_GIT_COMMIT_GRAPH_RE = re.compile(
    r"^(commit-graph-chain|graph-[0-9a-f]{40}\.graph)$",
    re.ASCII,
)
_SYSTEM_NAME_RE = re.compile(r"^[2-9](x[2-9])+$", re.ASCII)
_WITNESS_FILENAME_RE = re.compile(r"^upb_([2-9](?:x[2-9])+)_k([1-9][0-9]*)\.json$", re.ASCII)

_GIT_ALLOWED_TOP_FILES = frozenset((
    "AUTO_MERGE",
    "BISECT_LOG",
    "CHERRY_PICK_HEAD",
    "COMMIT_EDITMSG",
    "FETCH_HEAD",
    "HEAD",
    "MERGE_HEAD",
    "MERGE_MODE",
    "MERGE_MSG",
    "ORIG_HEAD",
    "REVERT_HEAD",
    "config",
    "description",
    "index",
    "packed-refs",
    "shallow",
))

_GIT_ALLOWED_TOP_DIRS = frozenset((
    "branches",
    "hooks",
    "info",
    "logs",
    "objects",
    "refs",
    "rr-cache",
))

_GIT_OBJECTS_INFO_FILES = frozenset((
    "packs",
    "alternates",
    "http-alternates",
    "commit-graph",
))

_PNG_COLOR_BIT_DEPTHS = {
    0: frozenset((1, 2, 4, 8, 16)),
    2: frozenset((8, 16)),
    3: frozenset((1, 2, 4, 8)),
    4: frozenset((8, 16)),
    6: frozenset((8, 16)),
}
_PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_PNG_CRITICAL_KNOWN = frozenset((b"IHDR", b"PLTE", b"IDAT", b"IEND"))

IMMUTABLE_RELEASE_SHA256 = {
    ".gitignore": "c305956278a3b9ce20f486519809fbbe87ceec2cf55e2ab39a85bfc954aa27c4",
    "LICENSE": "87139eeaa93ec7b45b301588027b7eac36bbdf2a43389ce15e93724649624c5b",
    "README.md": "21feaee960aefb7519326c93b84e3101711ff7e537a4721d28fc6841ed1ea704",
    "controls/corrupt_dropped_state_3x3x3_k8.json": "4a0594ed0c1a1dbd5d10671cb365e74003fdcdb9327a0062292c888aad01c781",
    "controls/corrupt_duplicate_state_2x3x3_k7.json": "78fd956606cc1f37237b51b9660c54cf85188504a74d1a253ade421ca2181061",
    "controls/corrupt_entry_party0_3x3x3_k8.json": "abd73a874b41939a0eac67fe5a544d656804924c04b797817f440a28bfcd3bd8",
    "controls/corrupt_entry_party1_3x3x3_k8.json": "ee2f7f3f9aa06ca424593e6ac97ceb9c4ec5a9bc20aa0f7d39a0917fcb41e6b0",
    "controls/corrupt_entry_party2_3x3x3_k8.json": "34a8543db97fffca2e5ae98bb610330167fe5475766985fe2da901027df9d7df",
    "controls/rejected_generator_bug_2x2x6_k9.json": "8a8c72ffc1a3165cce9d50cc982436444c3e5b45aaae146373ba06d28c04c26a",
    "data/dead_end_ledger.csv": "da448966489567abd9a190f6956458db13220e073e9cd4a98773e083c64f7811",
    "data/novelty_table.json": "66b7dc597a1412754b405c747d0c51db7646242a1bb9ce7aa9e73be7fdec02db",
    "data/spectrum_status.json": "c1df87a360275e5f5ff38f33a104135db0011c3a700c7fb7092eccb9a8cf35c5",
    "figures/spectrum.png": "6bfa9f2cc43f65fc764d4647704b3f51af2743d3e89f4587bf19f1f1f65668e9",
    "paper/summary.md": "fb2e72cb3920a378e589c50a0020efe24d8e7cbe6e898e0e38fa387f293d6c53",
    "verification/clean_nogo_2223.cpp": "153af21675467d8a1cdfbdadbfcdb1e631b895e888adb0c7a8b2dcb45e0f02ff",
    "verification/nogo_enumerate.cpp": "44c5bfc291ea0c90e5cc6970d235994b86bf5179703e4ce378f37d270b481dea",
    "witnesses/base/upb_2x2x2_k4.json": "ac42a101a3060c2f20f228ace4cd9932e784c505ab9e6bf2341ecab4211e28c4",
    "witnesses/base/upb_2x2x2x2_k6.json": "2ff65a40bde39dd4c23dc49de296465cd5148ca220ef907ff3969a3ef4a7a555",
    "witnesses/base/upb_2x2x2x2_k7.json": "2f5f0aa58537c9b7476d321305b19fdd4e786a31aeac59bb4a76abcf6dd29b6a",
    "witnesses/base/upb_2x2x2x2_k8.json": "4f5ae7528ab09c6386f49a703746cbb3a61a063efd79abc550ece580a1396d70",
    "witnesses/base/upb_2x2x2x2_k9.json": "44cb8cee49e2da0f7f28fc51163bd8bb606f4c39300a68442d5b6139cfdce4b2",
    "witnesses/base/upb_2x2x2x3_k8.json": "293dc7b4bf4069164d26c1563c0084657005f634a0b30cf168f2de4f28bc055c",
    "witnesses/base/upb_2x2x2x3_k9.json": "4f2ef1fdb8917d6f750321d0332ffb39a7e0729ff939c728f1ed9a77d4d39ff5",
    "witnesses/base/upb_2x2x3_k6.json": "d7e641b138292154f30b9d7a2954a64f0aa051768275b578ca59f199db4e056d",
    "witnesses/base/upb_2x2x3_k7.json": "a714521805d51ffad31d5347b919665f4578b841aa2291e50e8914b28f9eaa44",
    "witnesses/base/upb_2x2x3_k8.json": "97a4bdedd2e63cd52540a5745457fe82c37d03b09939af909ca05e72b576a05b",
    "witnesses/base/upb_2x2x3x3_k10.json": "03bba5115737ae15b306d0978a52c4d279d123137da719af4706a72ea2b48ade",
    "witnesses/base/upb_2x2x3x3_k11.json": "7aa45dee2a5f2095a4cc00e2a58502a8f4828ad40050de4751f672912535690d",
    "witnesses/base/upb_2x2x3x3_k8.json": "258476c652cfdd34dffb429799ab6be2dd1e5272a6fb689b00b5e87a4a88c7da",
    "witnesses/base/upb_2x2x3x3_k9.json": "dbe03d312e421d97a35450ef668a9120ee049ebc04ed3687fc17684d6d6064dd",
    "witnesses/base/upb_2x2x4_k6.json": "be3d774a75852fc4caa5b269df94de9e897623e4e7532c92f645d07d41e7b0ef",
    "witnesses/base/upb_2x2x4_k8.json": "756534558e05b7e9a978205529cba26f71b0a17fa642accb9e25fa09e94b43e4",
    "witnesses/base/upb_2x2x5_k8.json": "dd926cbe28fe9558d8f193b7fa7fce5e3287a4795f28b1c9d4fc3d52922b4e0e",
    "witnesses/base/upb_2x2x7_k10.json": "536e81b83ceac14b305ace3e1e233b55615acfd36c912e155c3490d206d41340",
    "witnesses/base/upb_2x3x3_k6.json": "7e5c8ca654ae7f406f2d76419b616c154a5513857680f005e3270db56818b73c",
    "witnesses/base/upb_2x3x3_k7.json": "11bac33a38ad3f7b9b164ea224dd1bf1f03ff5f71f1288d902db11e56e6f2082",
    "witnesses/base/upb_2x3x3_k8.json": "c171ff68c0c628f99c098c7fd7fb8d2903d4db14915d65413d29290f929dec9f",
    "witnesses/base/upb_2x3x3x3_k10.json": "849c021aaebddea14defc63c95b5d01b382c1fe1cf17040b360cef0d95601aaf",
    "witnesses/base/upb_2x3x3x3_k12.json": "27a51f78d0a3d21f8245a3dc58977345a88960b06c733f66320a54b494d0fdf9",
    "witnesses/base/upb_2x3x3x3_k8.json": "427410817739b5faa1389358721f7a857c35ebe903e331bc39d256e419194bbd",
    "witnesses/base/upb_2x3x3x3_k9.json": "5c5280bdac18d1e23a100d8237376db53c56a44a937a051457a00dbbdb72bd78",
    "witnesses/base/upb_2x3x4_k10.json": "5d5be5caf6df62f3ad20ccf68170f4ae6193ebf5bf0074ae29cb2d167d451428",
    "witnesses/base/upb_2x3x4_k11.json": "4b1a03aebc8d73b040709675bd6f61150062964900ede0e9415b1b92b3fdb2ac",
    "witnesses/base/upb_2x3x4_k8.json": "7f608edef3c18ce4aea1065d5fd61ee71791e0f523824b5830c9f1cd6245d1f5",
    "witnesses/base/upb_2x3x4_k9.json": "0e45bf274d771bedaffd33371d17718aa611dd732503a61b1ffd14a788a06a6b",
    "witnesses/base/upb_2x3x5_k10.json": "47d1ad93e2751281e67a2c08e40595f0792dbd0cc33d991378e07c1b944e5ccb",
    "witnesses/base/upb_2x3x5_k11.json": "3f1b08a4b0824fac82d02b3236365865d28d8aa77c94e973ad8ff5959b02e239",
    "witnesses/base/upb_2x3x5_k9.json": "229dd628d1f8cebd59f188a32670335275389a8f10c7962d0b10f382a37fcefa",
    "witnesses/base/upb_2x3x6_k10.json": "33d593b4bc71cc6a5916ffcb0ee6395ca00a63c64b1ba87a3943687db34d8f06",
    "witnesses/base/upb_2x3x6_k11.json": "ff8d1dfda7a3de947287014ede663d1d32dadfc4a701cc661ee5f871b4cf8bd9",
    "witnesses/base/upb_2x4x4_k10.json": "715d48ba6d0ded4212c0c9e38fbf0125912d64fc6b417f9146291172b86eacad",
    "witnesses/base/upb_2x4x4_k11.json": "57c16a51bc3c3c5937e65f899a34988731ace387e39b9a78782d7a3320133787",
    "witnesses/base/upb_2x4x4_k13.json": "05ee3c2789d671fbb0cc5ad249afd64b07115fe8a072a81e2c37319a37948627",
    "witnesses/base/upb_2x4x4_k15.json": "04ec8faa389423287ab7c32fc435336aaa9eac50aa7e4a13838a462652111c8d",
    "witnesses/base/upb_2x4x4_k8.json": "bde7ceeb35e80730f844157a46265c71340cbabec92fac57fe5ea8787919429b",
    "witnesses/base/upb_2x4x4_k9.json": "8b56307b025a1a633892af1a09ba0d4f3169a38cb04425166d0ccf60e6bac57f",
    "witnesses/base/upb_2x4x5_k10.json": "ea2532d18343b4636453ef768072d9a0265ed47409dcde569e162c5aa20b6d1e",
    "witnesses/base/upb_2x4x5_k11.json": "3619fd8bf6edc1043d7a2e1ee10eeaea1ae1b910e0a5838b28ad823faefee463",
    "witnesses/base/upb_2x4x5_k12.json": "04d476b530dea8e774ae1f6533091cafc8dea2544a8c8790718022c22baa30b4",
    "witnesses/base/upb_2x4x5_k13.json": "4c6d71287e8d4b6d1ec217a8a092d38e79d823adb39120d1e045b97dc5512761",
    "witnesses/base/upb_2x4x6_k10.json": "e9d4d04078a9265e4839e68dc65488ac0c2f546f9aa3b0a3a2af673dc197ddc8",
    "witnesses/base/upb_2x4x6_k11.json": "015cff5661de69097f53596662b69df73ab2fa21d52bbc7d71b8b95493af0e1e",
    "witnesses/base/upb_2x4x6_k12.json": "96e7df2f3b22e458ca0983dc2f39bde045388d0ff64fc0e31fc22f45b695b66b",
    "witnesses/base/upb_2x4x6_k13.json": "fe7c79bb3421fe5371c6bdd60c11786989045cf6dd5651a9476cfca12075cb8c",
    "witnesses/base/upb_3x3_k5.json": "d7bc0dbd8e32dfe8e9aa09c2ad1b40fb389eef51fc76b96c9919124baa4607a4",
    "witnesses/base/upb_3x3x3_k10.json": "3103c7ab1e3dbbd6a4817f44d51cb537a5564e504e3a763842e61eac44b0dac7",
    "witnesses/base/upb_3x3x3_k11.json": "f9a7d124517fea57ac9e4b433b15fdde287946ec30cc2e0764d7e7b91de1deba",
    "witnesses/base/upb_3x3x3_k12.json": "d03c418f565589d092e2717f7b399b58f4b4b4dc37f78938a029b52cb6fee54d",
    "witnesses/base/upb_3x3x3_k13.json": "253b95ff11e4a8cc0b7324cc42676537a8b6bdaa1c18deffeeb18df5c529008d",
    "witnesses/base/upb_3x3x3_k7.json": "34a7d196b2ddcda04a27db4f40f1d8d909c0eadbee1ae60d82cc4a2984ff0f2f",
    "witnesses/base/upb_3x3x3_k8.json": "cedaf813d46e1ed49c66663584bffff9a6cbab0ac4c715d38ca5b02d56805f1e",
    "witnesses/base/upb_3x3x3_k9.json": "1d59fec5077ec5e07d60ed8f37998f1db3fe40dc4fbf8d4e5c40d1295c28d3ac",
    "witnesses/base/upb_3x3x4_k10.json": "dab038323801dd913a2d0691db2c3bd4189587b765da3a045d2d9e0b8df16106",
    "witnesses/base/upb_3x3x4_k11.json": "fcbc5673b33ceb44fedcc854fea28ad431c86cb17b9a8ebba24a0a1e804de961",
    "witnesses/base/upb_3x3x4_k9.json": "4f9962b8d33e51251f5e8b9ba963e2a9d599257f9db63eb3f488df740abd312c",
    "witnesses/base/upb_3x3x5_k10.json": "381ed8a6a9dc0bda9f4f96191d774fdea12d855bf94a5f50c4b11f672e0bbaa1",
    "witnesses/base/upb_3x3x5_k11.json": "617cc01862055c998478afe596d2490d1db856f3c9ae3c29a0c92b799698f820",
    "witnesses/base/upb_3x3x5_k12.json": "9b83657bb2fbb3b3740cf2787f6faf55c3b47918b8616d04588352ef8432740b",
    "witnesses/base/upb_3x3x5_k9.json": "5951bf97e9fd3264b2868a58bf6707326379e66e473b3b1b5ee88a702fa7da99",
    "witnesses/base/upb_3x4_k6.json": "49a582351c64c9461fbb5faf917bcc85d7c1dc968519aa37f1bb49a18f9ac0d1",
    "witnesses/base/upb_3x4_k7.json": "b98bc496f3232335953835f34b5464d470fb7ff5154a4bf219ab35f5f1c6700d",
    "witnesses/base/upb_3x4_k8.json": "e38c18062bffe0f7c58d0cefad0424d3c04b1f88dda537e36c977ada83bcc9f1",
    "witnesses/base/upb_3x5_k10.json": "f0293ff4d3002d2d563db9378b1d2ec8916e2000017c265d4b9120507b7a2107",
    "witnesses/base/upb_3x5_k11.json": "2cb0c2910677395636c7abe8dd51b97d311f2de5c6f05205cd1e1d5c364552e1",
    "witnesses/base/upb_3x5_k7.json": "ef35f82174666428514fd3121c09338f4fe3178db6d513c901883e8f0271e704",
    "witnesses/base/upb_3x5_k8.json": "3a6ab5580b068253c9638bc053a9b99db069ff28ff02592a8400f03bb0ca305e",
    "witnesses/base/upb_3x5_k9.json": "be7def784e7a699723234ede29eebe90ae9170a70972ded2b1e1cd20f92f48e7",
    "witnesses/base/upb_4x4_k10.json": "7f7f756952c1b61874ba0765f920ab9ef0f12ce469d9d5eb2318ee8a1033b1e3",
    "witnesses/base/upb_4x4_k8.json": "4f4ad029f7dd8fd918c8755bca490693a1fe178af0f0ed6e06ffded2f763ee13",
    "witnesses/base/upb_4x4_k9.json": "608fa15db01f5b84b7d5af03ec4ae5346e23f910f55b8d6e8892bbe0f31d2146",
    "witnesses/derived/upb_2x2x2x3_k10.json": "c1dbfe13ca81d90bb160fac1ff0ae0a7be7748ea25ec2ea212a37520dcdd0cdd",
    "witnesses/derived/upb_2x2x3x3_k12.json": "76cd9e56c14cd540550d49114fa537df7b8037b09ecb8c798b66a7d746ec33bf",
    "witnesses/derived/upb_2x2x3x3_k13.json": "ae18baf6b264ae93ed99ea194517d9c0bb7762b2a5ec92fd41fb27a3bd061207",
    "witnesses/derived/upb_2x2x3x3_k14.json": "3d1861b2e3800561d1e4d38b980b6b114e151a9b5e0e9e3de9dd7c41879572ee",
    "witnesses/derived/upb_2x2x3x3_k15.json": "bfb88869e1f8ca566e76949e4c2e2af4f99c179bf62fc693d307551c6d2d4789",
    "witnesses/derived/upb_2x3x3x3_k14.json": "7a3ba0d2c1985c16503eb30b8b0be9ef558b1c253249503ef5b9cf3fa6393fbd",
    "witnesses/derived/upb_2x3x3x3_k15.json": "3190dc98c158d27e622a21b6bf0ec8e3df7b0c3fe4c34e76c793837fa32e9533",
    "witnesses/derived/upb_2x3x3x3_k16.json": "a23756dec13c08f56e6034916cff814f42f95f5e6046d1420260ad890b6d8980",
    "witnesses/derived/upb_2x3x3x3_k17.json": "0322157168a40b6d4519be67ea882ebf0f2262e8cde8dd0d32ac26ff2ba4cafe",
    "witnesses/derived/upb_2x3x3x3_k18.json": "44b0495f83b947e8445e0112a9c6909e1b31a2ae395ee80f622d53aaa9057ed9",
    "witnesses/derived/upb_2x3x3x3_k19.json": "bd84ee568a57f29479dff86ed6d072bc574dca4dca7c535fcfd07df7243c5ee8",
    "witnesses/derived/upb_2x3x3x3_k20.json": "03f43b47a52ef6cb3e11722817d554435b156aa8482dc6d029e3c75f4b1c2340",
    "witnesses/derived/upb_2x3x3x3_k21.json": "18fb182c95e0b4f5f68cfae2880f6a4298d104a4a94bf8523b43841f28ba0f14",
    "witnesses/derived/upb_2x3x3x3_k22.json": "20a23ce9148a7122a5de5384b0701da738ca4ef8f1cd09ebffcc7da63e5b55bc",
    "witnesses/derived/upb_2x3x3x3_k23.json": "59a2e52470e2587dd39363b62c868807503e791dfce1d298a2d64fd5f9bca542",
    "witnesses/derived/upb_2x3x3x3_k24.json": "15a3147f48da53350b39f01b0b93efca287fa50081e5f5d8e0e5cac21f6fb9b7",
    "witnesses/derived/upb_2x3x5_k12.json": "0ba5b8ade3f6cd0898cc9d1c8b091c64ee09f17b4db26286ac072cd61afdf79e",
    "witnesses/derived/upb_2x3x5_k13.json": "79ec801aa0a4bde5e5819c9800093c9b6d063ada1baa6f26f94dfc313169612b",
    "witnesses/derived/upb_2x3x5_k14.json": "e54019b948dbb1b4ff972694533cf2cb3c2453703fae4cbfd9ac9481a37a04a1",
    "witnesses/derived/upb_2x3x6_k12.json": "0d17c98159cc377965fe359c510cc2e60fefc7b09c2609cd8c4610e991433e4e",
    "witnesses/derived/upb_2x3x6_k13.json": "14bf657fcd0858659a81a152321ae1b255f97b1d836b7aff5a36769af7d35e50",
    "witnesses/derived/upb_2x3x6_k14.json": "f5842891e7c3c5098953d3ac4061997343046c3eea5421a4b89bbfd64c69ad0d",
    "witnesses/derived/upb_2x3x6_k15.json": "4d2ff471709dd627630351d405cfb6e1dc2cabfbfb2869daf7c5dcd609cb7c4c",
    "witnesses/derived/upb_2x3x6_k16.json": "343bc70deedfb329855655a124d9f14b7de474bee0cb3f15f32c282f3a650e14",
    "witnesses/derived/upb_2x3x6_k17.json": "1158b302b3e8b73ab8213aceb31a344380080f8b35a23ca40784825c2dbf3d8f",
    "witnesses/derived/upb_2x4x4_k12.json": "64ba30429776cea974973616125c030161803e4fb43427279b7a90060d45c998",
    "witnesses/derived/upb_2x4x4_k14.json": "493bea93a8fd86cb267d65123a44c4f40292f8b49ebc5bfbecc2e2fb4a4dd9e2",
    "witnesses/derived/upb_2x4x5_k14.json": "9117654b5db62da8043bcdb647a62c5f02f61a12e73f7881d43fc0a468d33096",
    "witnesses/derived/upb_2x4x5_k15.json": "917836cafa6abc39b241776e242d5e0b12743f57bfb167f9ce352dc934371fab",
    "witnesses/derived/upb_2x4x5_k16.json": "d3490f9d5b0739316fe59e695db8b2d08d12792fb41ad54a3c60e88567321bbd",
    "witnesses/derived/upb_2x4x5_k17.json": "d07847a8bf31b826f7a88bb96d8fc83d38b7d02ac35d1ea3564105c0a2b6ace5",
    "witnesses/derived/upb_2x4x6_k14.json": "ed4bc79e70553b09d1883f113612d17002275d43da16b98f6cef593161cae174",
    "witnesses/derived/upb_2x4x6_k15.json": "dcc73aa94edad960bcf11cc13f2ffa30ace0351a8615f0d5ca376b535f1552f7",
    "witnesses/derived/upb_2x4x6_k16.json": "2fe1cfc7cb0c37ca439c07b225d651955c72ab4d57b3fdabc58cfdf20d05cc62",
    "witnesses/derived/upb_2x4x6_k17.json": "6225a79efc1e0d4733be36a85b27f2e17c826a9d6c883433ddc09cb84e00572f",
    "witnesses/derived/upb_2x4x6_k18.json": "15d8099f035b78b728f915f94ea931a2b6693600b34ed14d6c3e87fdf646639a",
    "witnesses/derived/upb_2x4x6_k19.json": "1bc7c818f3dea261f488256ac21b43a8063c0001af851dde01dc470450feb7e6",
    "witnesses/derived/upb_2x4x6_k20.json": "04d5717d39382495caeb365150b622f18d5704c363a08b78f9a1e64e94aba6b4",
    "witnesses/derived/upb_2x4x6_k21.json": "b19311998e60f5395631f351a43ef12f67439ede976ff37097b60b43d601bb7d",
    "witnesses/derived/upb_2x4x6_k22.json": "3791ba2c039a241543503e1fb16929586af3ce8324e83d51c55929e34feead01",
    "witnesses/derived/upb_2x4x6_k23.json": "de873279fd82cbadac8433e68037417ffddd8512d347311e92388f3d86748a4e",
    "witnesses/derived/upb_3x3x4_k12.json": "88b708ceead5ab914c0c1892c878f917894afb126edca3685bb321611f263951",
    "witnesses/derived/upb_3x3x4_k13.json": "b713958c77b483a34eea0b13c5a499bbde1a66c698ad4fcfcabb5bbb98a9bda7",
    "witnesses/derived/upb_3x3x4_k14.json": "5dc5c30b686d67c172833627882f6af55aab402861916bdddf5edf3c25a4f2f3",
    "witnesses/derived/upb_3x3x4_k15.json": "7a60d4ea379e57d12b0493843e54831590f9361c8b885b87cf2e85d3e5523aea",
    "witnesses/derived/upb_3x3x4_k16.json": "4097ceb66be3c878fb9c8bc434998faa4054d8f251fb20e7b9b95e98b1baefe7",
    "witnesses/derived/upb_3x3x5_k13.json": "3ef203c56c469e93ac4b2ed4a205c096d0d8ec681a057292972d6452c80a1ef3",
    "witnesses/derived/upb_3x3x5_k14.json": "42bd2d3575b771771c0052f8976b2ed3231df1aeebfd2925f9b7fb4b9361b6bd",
    "witnesses/derived/upb_3x3x5_k15.json": "1123cbbb3542459fabf36045d83b7e48c85feeea2c927832890c1c2629043c4e",
    "witnesses/derived/upb_3x3x5_k16.json": "3815082806ea4354c9ac75e17a0ffd09fdda66ef20e292a57b8b46f6f55c955e",
    "witnesses/derived/upb_3x3x5_k17.json": "db51c1b176d1b6012f28efc3568e97fa76d7f8e47f5e11f08d1ba65f29022948",
    "witnesses/derived/upb_3x3x5_k18.json": "280c5a8e175ad0fcc123ba605823636b6326fa3c0121344b848dec4540825643",
    "witnesses/derived/upb_3x3x5_k19.json": "d64671717025a579f691626e4b08f50b00eb93414b2ba6b05850a1e9b3284c5c",
    "witnesses/derived/upb_3x3x5_k20.json": "8c055bd454a26ae79664bb6474d9f6efe11c271e66e3279df7e2c1b792be1782",
    "witnesses/derived/upb_3x3x5_k21.json": "55cddd80430839810d7a5e0067591268ccf4c7ccdd707bf2944f112b60b9d0e6",
}

EXPECTED_MUTABLE_FILES = frozenset((
    ".zenodo.json",
    "figures/make_spectrum.py",
    "solver/abstract_nogo.py",
    "solver/case_224.py",
    "solver/closure.py",
    "solver/graph_realize.py",
    "solver/upb_sat.py",
    "verification/_io_guard.py",
    "verification/clean_verify.py",
    "verification/verify_upb.py",
))

EXPECTED_MANIFEST_FILES = frozenset(IMMUTABLE_RELEASE_SHA256.keys()) | EXPECTED_MUTABLE_FILES

EXPECTED_REPO_DIRS = frozenset((
    "controls",
    "data",
    "figures",
    "paper",
    "solver",
    "verification",
    "witnesses",
    "witnesses/base",
    "witnesses/derived",
))


def require(cond, msg):
    """Always-on invariant check active under -O and -OO."""
    if not cond:
        raise ValueError(msg)


def python_subprocess_flags():
    """Return Python flags preserving -B and current -O / -OO optimization level."""
    flags = ["-B"]
    if sys.flags.optimize >= 2:
        flags.append("-OO")
    elif sys.flags.optimize == 1:
        flags.append("-O")
    return flags


def require_exact_int(value, label, *, min_value=None, max_value=None):
    """Validate that value is an exact int (rejecting bool) within optional bounds."""
    if type(value) is not int:
        raise ValueError(f"{label}: expected exact int, got {type(value).__name__}")
    if min_value is not None and value < min_value:
        raise ValueError(f"{label}: integer below minimum {min_value}")
    if max_value is not None and value > max_value:
        raise ValueError(f"{label}: integer above maximum {max_value}")
    return value


def format_int_summary(value):
    """Format an exact integer without triggering huge decimal conversion."""
    require_exact_int(value, "integer summary value")
    mag = abs(value)
    if mag.bit_length() <= 40:
        return str(value)
    if mag.bit_length() <= 100000:
        digits = int(math.floor(math.log10(mag))) + 1
        return f"{digits}-digit int"
    return f"{mag.bit_length()}-bit int"


def validate_strict_text_str(text, label="text"):
    """Reject non-str, unpaired UTF-16 surrogates, and forbidden control/line-break chars."""
    if not isinstance(text, str):
        raise ValueError(f"{label}: expected str, got {type(text).__name__}")
    for ch in text:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF:
            raise ValueError(f"{label}: unpaired UTF-16 surrogate U+{code:04X} rejected")
        if ch in FORBIDDEN_TEXT_CHARS:
            raise ValueError(f"{label}: forbidden character U+{code:04X} rejected")
    return text


def decode_strict_utf8_text(raw, *, require_trailing_lf=False, label="file"):
    """Decode raw bytes as strict UTF-8 LF-only text rejecting BOM, NUL, CR, and Unicode line breaks."""
    if not isinstance(raw, (bytes, bytearray)):
        raise ValueError(f"{label}: expected bytes")
    data = bytes(raw)
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{label}: UTF-8 BOM rejected")
    if b"\x00" in data:
        raise ValueError(f"{label}: NUL byte rejected")
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label}: invalid UTF-8: {exc}") from exc
    validate_strict_text_str(text, label=label)
    if require_trailing_lf:
        if not text or not text.endswith("\n"):
            raise ValueError(f"{label}: missing required trailing LF")
    return text


def _is_macos_system_symlink(cur, comp, st_mode):
    if sys.platform != "darwin" or cur != "/" or comp not in ("tmp", "var", "etc"):
        return None
    if not stat.S_ISLNK(st_mode):
        return None
    nxt = "/" + comp
    target = os.readlink(nxt)
    expected = (f"private/{comp}", f"/private/{comp}")
    if target not in expected:
        raise ValueError(f"Unexpected root symlink target for {nxt}: {target!r}")
    resolved = f"/private/{comp}"
    st_res = os.lstat(resolved)
    if stat.S_ISLNK(st_res.st_mode) or not stat.S_ISDIR(st_res.st_mode):
        raise ValueError(f"Resolved macOS system directory is invalid: {resolved}")
    return resolved


def resolve_safe_path(raw_path, *, base_dir=None, expect="any", allow_missing_leaf=False):
    """Resolve a raw POSIX path component-by-component before any lexical collapsing.

    Rejects untrusted symlinks (allowing only macOS leading /tmp, /var, /etc OS symlinks),
    rejects ., .., trailing /, or descent through non-directories (e.g. file/., file/, file/../x, sym/../x).
    """
    require(isinstance(raw_path, str) and raw_path != "", "Path must be a non-empty string")
    validate_strict_text_str(raw_path, label="path")
    require(expect in ("any", "file", "dir"), f"Unsupported expect mode: {expect!r}")

    trailing_slash = raw_path.endswith("/")
    if raw_path.startswith("/"):
        cur = "/"
        rest = raw_path.lstrip("/")
    else:
        raw_base = os.getcwd() if base_dir is None else base_dir
        cur = resolve_safe_path(raw_base, expect="dir")
        rest = raw_path

    parts = [p for p in rest.split("/") if p != ""]
    for idx, comp in enumerate(parts):
        is_last = idx == len(parts) - 1
        if comp == ".":
            st_cur = os.lstat(cur)
            require(
                not stat.S_ISLNK(st_cur.st_mode) and stat.S_ISDIR(st_cur.st_mode),
                f"Cannot traverse '.' on non-directory: {raw_path}",
            )
            continue
        if comp == "..":
            st_cur = os.lstat(cur)
            require(
                not stat.S_ISLNK(st_cur.st_mode) and stat.S_ISDIR(st_cur.st_mode),
                f"Cannot traverse '..' on non-directory: {raw_path}",
            )
            cur = os.path.dirname(cur)
            continue

        st_cur = os.lstat(cur)
        require(
            not stat.S_ISLNK(st_cur.st_mode) and stat.S_ISDIR(st_cur.st_mode),
            f"Cannot descend from non-directory: {raw_path}",
        )
        nxt = "/" + comp if cur == "/" else cur + "/" + comp
        try:
            st_nxt = os.lstat(nxt)
        except FileNotFoundError as exc:
            if allow_missing_leaf and is_last and not trailing_slash:
                cur = nxt
                break
            raise ValueError(f"Path does not exist: {raw_path}") from exc

        mac_resolved = _is_macos_system_symlink(cur, comp, st_nxt.st_mode)
        if mac_resolved is not None:
            cur = mac_resolved
            continue

        if stat.S_ISLNK(st_nxt.st_mode):
            raise ValueError(f"Symlink component rejected in path: {raw_path}")
        if not is_last and not stat.S_ISDIR(st_nxt.st_mode):
            raise ValueError(f"Non-directory intermediate component in path: {raw_path}")
        cur = nxt

    if trailing_slash:
        try:
            st_end = os.lstat(cur)
        except FileNotFoundError as exc:
            raise ValueError(f"Trailing slash on missing path: {raw_path}") from exc
        require(
            not stat.S_ISLNK(st_end.st_mode) and stat.S_ISDIR(st_end.st_mode),
            f"Trailing slash on non-directory rejected: {raw_path}",
        )

    if expect == "file":
        require(not trailing_slash, f"Expected regular file, got trailing slash: {raw_path}")
        try:
            st_end = os.lstat(cur)
        except FileNotFoundError as exc:
            raise ValueError(f"Expected regular file does not exist: {raw_path}") from exc
        require(
            not stat.S_ISLNK(st_end.st_mode) and stat.S_ISREG(st_end.st_mode),
            f"Expected regular file, got non-regular path: {raw_path}",
        )
    elif expect == "dir":
        try:
            st_end = os.lstat(cur)
        except FileNotFoundError as exc:
            raise ValueError(f"Expected directory does not exist: {raw_path}") from exc
        require(
            not stat.S_ISLNK(st_end.st_mode) and stat.S_ISDIR(st_end.st_mode),
            f"Expected directory, got non-directory path: {raw_path}",
        )
    return cur


def read_regular_bytes(
    raw_path,
    *,
    max_bytes=DEFAULT_MAX_FILE_BYTES,
    bytes_cache=None,
    cache_key=None,
    base_dir=None,
):
    """Non-blocking regular-file reader rejecting symlinks, FIFOs, devices, and oversized files."""
    path = resolve_safe_path(raw_path, base_dir=base_dir, expect="file")
    key = path if cache_key is None else cache_key
    if bytes_cache is not None and key in bytes_cache:
        return bytes_cache[key]

    st_pre = os.lstat(path)
    require(
        not stat.S_ISLNK(st_pre.st_mode) and stat.S_ISREG(st_pre.st_mode),
        f"Refusing non-regular file: {raw_path}",
    )

    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    fd = os.open(path, flags)
    try:
        st_fd = os.fstat(fd)
        require(stat.S_ISREG(st_fd.st_mode), f"Opened descriptor is not a regular file: {raw_path}")
        require(
            (st_fd.st_dev, st_fd.st_ino) == (st_pre.st_dev, st_pre.st_ino),
            f"File identity changed during open: {raw_path}",
        )
        if max_bytes is not None:
            require(
                st_fd.st_size <= max_bytes,
                f"File exceeds size limit ({st_fd.st_size} > {max_bytes}): {raw_path}",
            )
        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                raise ValueError(f"File exceeded size limit while reading: {raw_path}")
            chunks.append(chunk)
        data = b"".join(chunks)
    finally:
        os.close(fd)

    if bytes_cache is not None:
        bytes_cache[key] = data
    return data


def _validate_json_tree(root_obj, *, allow_floats=False, label="json"):
    stack = [root_obj]
    while stack:
        cur = stack.pop()
        t = type(cur)
        if t is dict:
            for k, v in cur.items():
                validate_strict_text_str(k, label=f"{label} key")
                stack.append(v)
        elif t is list:
            stack.extend(cur)
        elif t is str:
            validate_strict_text_str(cur, label=f"{label} string")
        elif t is int or t is bool or cur is None:
            continue
        elif t is float:
            require(allow_floats, f"{label}: float value rejected")
            require(math.isfinite(cur), f"{label}: non-finite float rejected")
            require(not (cur == 0.0 and math.copysign(1.0, cur) < 0.0), f"{label}: -0.0 rejected")
        else:
            raise ValueError(f"{label}: unsupported JSON value type {t.__name__}")


def parse_strict_json(raw_bytes, *, require_trailing_lf=False, allow_floats=False, label="json"):
    """Single strict JSON parser with constant/float/int/duplicate-key hooks and tree check."""
    text = decode_strict_utf8_text(raw_bytes, require_trailing_lf=require_trailing_lf, label=label)

    def _reject_constant(token):
        raise ValueError(f"{label}: forbidden JSON constant {token!r}")

    def _parse_int(token):
        if token == "-0":
            raise ValueError(f"{label}: negative zero integer '-0' rejected")
        return int(token)

    def _parse_float(token):
        if not allow_floats:
            raise ValueError(f"{label}: float token rejected in integer-only JSON")
        val = float(token)
        if not math.isfinite(val):
            raise ValueError(f"{label}: float overflow rejected")
        if val == 0.0 and math.copysign(1.0, val) < 0.0:
            raise ValueError(f"{label}: negative zero float '-0.0' rejected")
        mantissa = token.split("e", 1)[0].split("E", 1)[0]
        if val == 0.0 and any("1" <= ch <= "9" for ch in mantissa):
            raise ValueError(f"{label}: float underflow to zero rejected")
        return val

    def _no_duplicate_keys(pairs):
        out = {}
        for k, v in pairs:
            validate_strict_text_str(k, label=f"{label} key")
            if k in out:
                raise ValueError(f"{label}: duplicate JSON key {k!r}")
            out[k] = v
        return out

    try:
        obj = json.loads(
            text,
            parse_constant=_reject_constant,
            parse_int=_parse_int,
            parse_float=_parse_float,
            object_pairs_hook=_no_duplicate_keys,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label}: invalid JSON: {exc}") from exc

    _validate_json_tree(obj, allow_floats=allow_floats, label=label)
    return obj


def load_strict_json(
    raw_path,
    *,
    require_trailing_lf=False,
    allow_floats=False,
    max_bytes=DEFAULT_MAX_FILE_BYTES,
    bytes_cache=None,
    cache_key=None,
    base_dir=None,
):
    """Read a regular file non-blockingly and parse via the single strict JSON parser."""
    raw = read_regular_bytes(
        raw_path,
        max_bytes=max_bytes,
        bytes_cache=bytes_cache,
        cache_key=cache_key,
        base_dir=base_dir,
    )
    return parse_strict_json(
        raw,
        require_trailing_lf=require_trailing_lf,
        allow_floats=allow_floats,
        label=str(raw_path),
    )


def dump_strict_json(obj, **kwargs):
    """Serialize JSON with allow_nan=False enforced."""
    opts = dict(kwargs)
    opts["allow_nan"] = False
    return json.dumps(obj, **opts)


def validate_orcid_iso7064(orcid):
    """Validate an ASCII ORCID identifier using ISO 7064 MOD 11-2."""
    require(isinstance(orcid, str), "ORCID must be a string")
    require(_ORCID_RE.fullmatch(orcid) is not None, f"Invalid ASCII ORCID syntax: {orcid!r}")
    digits = orcid.replace("-", "")
    total = 0
    for ch in digits[:15]:
        total = (total + (ord(ch) - ord("0"))) * 2
    rem = total % 11
    result = (12 - rem) % 11
    expected = "X" if result == 10 else str(result)
    require(digits[15] == expected, f"ORCID ISO 7064 MOD 11-2 checksum mismatch: {orcid!r}")
    return orcid


def validate_zenodo_metadata(raw_bytes):
    """Validate .zenodo.json against a closed schema and ORCID ISO 7064 MOD 11-2."""
    meta = parse_strict_json(
        raw_bytes,
        require_trailing_lf=True,
        allow_floats=False,
        label=".zenodo.json",
    )
    require(isinstance(meta, dict), ".zenodo.json must be a JSON object")
    required_keys = frozenset((
        "title",
        "upload_type",
        "license",
        "creators",
        "description",
        "keywords",
        "language",
    ))
    optional_keys = frozenset(("version",))
    keys = frozenset(meta.keys())
    require(required_keys <= keys, f".zenodo.json missing required keys: {sorted(required_keys - keys)}")
    require(keys <= (required_keys | optional_keys), f".zenodo.json unexpected keys: {sorted(keys - (required_keys | optional_keys))}")

    require(isinstance(meta["title"], str) and bool(meta["title"].strip()), ".zenodo.json title must be non-empty string")
    require(meta["upload_type"] == "dataset", ".zenodo.json upload_type must be 'dataset'")
    require(meta["license"] == "MIT", ".zenodo.json license must be 'MIT'")
    require(meta["language"] == "eng", ".zenodo.json language must be 'eng'")
    require(isinstance(meta["description"], str) and bool(meta["description"].strip()), ".zenodo.json description must be non-empty string")

    if "version" in meta:
        require(
            isinstance(meta["version"], str) and _VERSION_RE.fullmatch(meta["version"]) is not None,
            ".zenodo.json version has invalid syntax",
        )

    keywords = meta["keywords"]
    require(isinstance(keywords, list) and len(keywords) >= 1, ".zenodo.json keywords must be non-empty list")
    seen_kw = set()
    for kw in keywords:
        require(isinstance(kw, str) and bool(kw.strip()), ".zenodo.json keyword must be non-empty string")
        require(kw not in seen_kw, f".zenodo.json duplicate keyword: {kw!r}")
        seen_kw.add(kw)

    creators = meta["creators"]
    require(isinstance(creators, list) and len(creators) >= 1, ".zenodo.json creators must be non-empty list")
    creator_allowed = frozenset(("name", "affiliation", "orcid"))
    found_primary = False
    for creator in creators:
        require(isinstance(creator, dict), ".zenodo.json creator entry must be an object")
        ckeys = frozenset(creator.keys())
        require("name" in ckeys, ".zenodo.json creator missing name")
        require(ckeys <= creator_allowed, f".zenodo.json creator has unexpected keys: {sorted(ckeys - creator_allowed)}")
        require(isinstance(creator["name"], str) and bool(creator["name"].strip()), ".zenodo.json creator name invalid")
        if "affiliation" in creator:
            require(
                isinstance(creator["affiliation"], str) and bool(creator["affiliation"].strip()),
                ".zenodo.json creator affiliation invalid",
            )
        if "orcid" in creator:
            validate_orcid_iso7064(creator["orcid"])
        if creator["name"] == EXPECTED_CREATOR_NAME:
            require(
                creator.get("orcid") == EXPECTED_ORCID,
                f".zenodo.json creator {EXPECTED_CREATOR_NAME!r} must carry ORCID {EXPECTED_ORCID}",
            )
            found_primary = True
    require(found_primary, f".zenodo.json missing creator {EXPECTED_CREATOR_NAME!r}")
    return meta


def validate_novelty_table(data):
    """Validate data/novelty_table.json closed schema and partition invariants."""
    require(isinstance(data, dict) and len(data) == 18, "novelty_table.json must map 18 systems")
    expected_entry_keys = frozenset(("min", "max", "prior", "new", "impossible", "open", "complete"))
    total_new = 0
    for sys_name, info in data.items():
        require(
            isinstance(sys_name, str) and _SYSTEM_NAME_RE.fullmatch(sys_name) is not None,
            f"Invalid system name in novelty_table.json: {sys_name!r}",
        )
        require(isinstance(info, dict), f"novelty_table.json entry for {sys_name} must be object")
        require(
            frozenset(info.keys()) == expected_entry_keys,
            f"novelty_table.json entry keys mismatch for {sys_name}",
        )
        mn = require_exact_int(info["min"], f"{sys_name}.min", min_value=4)
        mx = require_exact_int(info["max"], f"{sys_name}.max", min_value=mn)
        require(type(info["complete"]) is bool, f"{sys_name}.complete must be bool")

        buckets = []
        for field in ("prior", "new", "impossible", "open"):
            vals = info[field]
            require(isinstance(vals, list), f"{sys_name}.{field} must be list")
            for idx, v in enumerate(vals):
                require_exact_int(v, f"{sys_name}.{field}[{idx}]", min_value=mn, max_value=mx)
            require(vals == sorted(set(vals)), f"{sys_name}.{field} must be strictly ascending unique ints")
            buckets.append(set(vals))

        union_all = set().union(*buckets)
        require(
            sum(len(b) for b in buckets) == len(union_all),
            f"{sys_name}: overlapping categories in novelty_table.json",
        )
        require(
            union_all == set(range(mn, mx + 1)),
            f"{sys_name}: categories do not partition [{mn}, {mx}]",
        )
        require(
            info["complete"] == (len(info["open"]) == 0),
            f"{sys_name}: complete flag disagrees with open list",
        )
        total_new += len(info["new"])
    require(total_new == 36, f"Expected 36 new sizes in novelty_table.json, got {total_new}")
    return data


def validate_spectrum_status(data):
    """Validate data/spectrum_status.json closed schema and integer types."""
    require(isinstance(data, dict) and len(data) == 18, "spectrum_status.json must map 18 systems")
    expected_keys = frozenset(("min", "max", "table", "holes", "direct", "derived", "open"))
    for sys_name, info in data.items():
        require(
            isinstance(sys_name, str) and _SYSTEM_NAME_RE.fullmatch(sys_name) is not None,
            f"Invalid system name in spectrum_status.json: {sys_name!r}",
        )
        require(isinstance(info, dict), f"spectrum_status.json entry for {sys_name} must be object")
        require(frozenset(info.keys()) == expected_keys, f"spectrum_status.json keys mismatch for {sys_name}")
        mn = require_exact_int(info["min"], f"spectrum_status.{sys_name}.min", min_value=4)
        mx = require_exact_int(info["max"], f"spectrum_status.{sys_name}.max", min_value=mn)
        for field in ("table", "holes", "direct", "derived", "open"):
            vals = info[field]
            require(isinstance(vals, list), f"spectrum_status.{sys_name}.{field} must be list")
            for idx, v in enumerate(vals):
                require_exact_int(v, f"spectrum_status.{sys_name}.{field}[{idx}]", min_value=mn, max_value=mx)
            require(vals == sorted(set(vals)), f"spectrum_status.{sys_name}.{field} must be strictly ascending")
    return data


def validate_dead_end_ledger(raw_bytes):
    """Validate data/dead_end_ledger.csv as strict UTF-8 LF-only 4-column CSV."""
    text = decode_strict_utf8_text(raw_bytes, require_trailing_lf=True, label="data/dead_end_ledger.csv")
    lines = text[:-1].split("\n")
    require(len(lines) >= 2, "data/dead_end_ledger.csv must have header and rows")
    rows = list(csv.reader(lines))
    require(
        rows[0] == ["system", "size_k", "live_record_or_source", "outcome"],
        "data/dead_end_ledger.csv header mismatch",
    )
    for idx, row in enumerate(rows[1:], start=2):
        require(len(row) == 4, f"data/dead_end_ledger.csv line {idx} must have 4 columns")
        require(_SYSTEM_NAME_RE.fullmatch(row[0]) is not None, f"Invalid system on CSV line {idx}")
        require(row[1].isascii() and row[1].isdigit() and int(row[1]) >= 1, f"Invalid size_k on CSV line {idx}")
    return len(rows) - 1


def _validate_git_ref_name(ref_name):
    """Validate git ref name according to git-check-ref-format rules."""
    require(isinstance(ref_name, str) and ref_name != "", "Empty git ref name")
    require(ref_name.isascii(), f"Non-ASCII git ref name rejected: {ref_name!r}")
    require(ref_name.startswith("refs/"), f"Git ref must start with 'refs/': {ref_name!r}")
    require(not ref_name.endswith("/"), f"Git ref must not end with '/': {ref_name!r}")
    require("//" not in ref_name, f"Git ref must not contain '//': {ref_name!r}")
    require(".." not in ref_name, f"Git ref must not contain '..': {ref_name!r}")
    require("@{" not in ref_name, f"Git ref must not contain '@{{': {ref_name!r}")
    for ch in ref_name:
        code = ord(ch)
        if code < 0x20 or code == 0x7F or ch in (" ", "~", "^", ":", "?", "*", "[", "\\"):
            raise ValueError(f"Forbidden character in git ref name: {ref_name!r}")
    parts = ref_name.split("/")
    require(len(parts) >= 2, f"Git ref too short: {ref_name!r}")
    for comp in parts:
        require(comp != "", f"Empty component in git ref name: {ref_name!r}")
        require(comp != "@", f"Forbidden '@' component in git ref name: {ref_name!r}")
        require(not comp.startswith("."), f"Leading '.' in git ref component: {ref_name!r}")
        require(not comp.endswith("."), f"Trailing '.' in git ref component: {ref_name!r}")
        require(not comp.endswith(".lock"), f"Forbidden '.lock' suffix in git ref component: {ref_name!r}")
    return ref_name


def _validate_git_ref_content(raw_bytes, label):
    text = decode_strict_utf8_text(raw_bytes, require_trailing_lf=True, label=label)
    lines = text[:-1].split("\n")
    require(len(lines) == 1, f"{label}: expected single line")
    line = lines[0]
    if line.startswith("ref: "):
        _validate_git_ref_name(line[5:])
    else:
        require(_SHA1_HEX_RE.fullmatch(line) is not None, f"{label}: invalid SHA-1 or ref target")


def _raise_walk_error(exc):
    raise ValueError(f"Unreadable directory during walk: {exc}") from exc


def validate_git_dir(git_dir_path):
    """Strictly validate top-level .git directory structure and contents."""
    st_git = os.lstat(git_dir_path)
    require(
        not stat.S_ISLNK(st_git.st_mode) and stat.S_ISDIR(st_git.st_mode),
        ".git must be a non-symlink directory",
    )

    try:
        top_entries = sorted(os.listdir(git_dir_path))
    except OSError as exc:
        raise ValueError(f"Cannot list .git directory: {exc}") from exc

    for name in top_entries:
        full = os.path.join(git_dir_path, name)
        st = os.lstat(full)
        require(not stat.S_ISLNK(st.st_mode), f"Symlink rejected in .git: {name}")
        if stat.S_ISDIR(st.st_mode):
            require(name in _GIT_ALLOWED_TOP_DIRS, f"Disallowed top-level .git directory: {name!r}")
        elif stat.S_ISREG(st.st_mode):
            require(name in _GIT_ALLOWED_TOP_FILES, f"Disallowed top-level .git file: {name!r}")
        else:
            raise ValueError(f"Non-regular entry rejected in .git: {name!r}")

    require("HEAD" in top_entries, ".git/HEAD missing")
    require("config" in top_entries, ".git/config missing")
    head_bytes = read_regular_bytes(os.path.join(git_dir_path, "HEAD"))
    _validate_git_ref_content(head_bytes, ".git/HEAD")

    config_bytes = read_regular_bytes(os.path.join(git_dir_path, "config"))
    config_text = decode_strict_utf8_text(config_bytes, require_trailing_lf=False, label=".git/config")
    config_lines = [line.strip() for line in config_text.split("\n")]
    require("[core]" in config_lines, ".git/config missing [core] section")

    # Validate .git/objects/
    objects_dir = os.path.join(git_dir_path, "objects")
    if os.path.exists(objects_dir):
        for name in sorted(os.listdir(objects_dir)):
            full = os.path.join(objects_dir, name)
            st = os.lstat(full)
            require(not stat.S_ISLNK(st.st_mode) and stat.S_ISDIR(st.st_mode), f"Unexpected non-dir in .git/objects: {name!r}")
            if name == "info":
                for iname in sorted(os.listdir(full)):
                    ifull = os.path.join(full, iname)
                    ist = os.lstat(ifull)
                    require(not stat.S_ISLNK(ist.st_mode), f"Symlink in .git/objects/info: {iname!r}")
                    if iname == "commit-graphs":
                        require(stat.S_ISDIR(ist.st_mode), ".git/objects/info/commit-graphs must be directory")
                        for gname in sorted(os.listdir(ifull)):
                            gfull = os.path.join(ifull, gname)
                            gst = os.lstat(gfull)
                            require(
                                not stat.S_ISLNK(gst.st_mode) and stat.S_ISREG(gst.st_mode),
                                f"Invalid entry in .git/objects/info/commit-graphs: {gname!r}",
                            )
                            require(
                                _GIT_COMMIT_GRAPH_RE.fullmatch(gname) is not None,
                                f"Disallowed file in .git/objects/info/commit-graphs: {gname!r}",
                            )
                    else:
                        require(
                            iname in _GIT_OBJECTS_INFO_FILES and stat.S_ISREG(ist.st_mode),
                            f"Disallowed entry in .git/objects/info: {iname!r}",
                        )
            elif name == "pack":
                for pname in sorted(os.listdir(full)):
                    pfull = os.path.join(full, pname)
                    pst = os.lstat(pfull)
                    require(
                        not stat.S_ISLNK(pst.st_mode) and stat.S_ISREG(pst.st_mode),
                        f"Disallowed non-regular entry in .git/objects/pack: {pname!r}",
                    )
                    require(
                        _GIT_PACK_FILE_RE.fullmatch(pname) is not None,
                        f"Disallowed file in .git/objects/pack: {pname!r}",
                    )
            else:
                require(_GIT_OBJ_DIR_RE.fullmatch(name) is not None, f"Disallowed directory in .git/objects: {name!r}")
                for oname in sorted(os.listdir(full)):
                    ofull = os.path.join(full, oname)
                    ost = os.lstat(ofull)
                    require(
                        not stat.S_ISLNK(ost.st_mode) and stat.S_ISREG(ost.st_mode),
                        f"Disallowed non-regular entry in .git/objects/{name}: {oname!r}",
                    )
                    require(
                        _GIT_OBJ_FILE_RE.fullmatch(oname) is not None,
                        f"Disallowed file in .git/objects/{name}: {oname!r}",
                    )

    # Validate .git/refs/
    refs_dir = os.path.join(git_dir_path, "refs")
    if os.path.exists(refs_dir):
        for cur_dir, subdirs, files in os.walk(refs_dir, topdown=True, onerror=_raise_walk_error, followlinks=False):
            subdirs.sort()
            files.sort()
            for dname in subdirs:
                dfull = os.path.join(cur_dir, dname)
                dst = os.lstat(dfull)
                require(not stat.S_ISLNK(dst.st_mode) and stat.S_ISDIR(dst.st_mode), f"Symlink dir in .git/refs: {dfull}")
                rel = os.path.relpath(dfull, refs_dir).replace(os.sep, "/")
                _validate_git_ref_name("refs/" + rel)
            for fname in files:
                ffull = os.path.join(cur_dir, fname)
                fst = os.lstat(ffull)
                require(not stat.S_ISLNK(fst.st_mode) and stat.S_ISREG(fst.st_mode), f"Invalid ref entry in .git/refs: {ffull}")
                rel = os.path.relpath(ffull, refs_dir).replace(os.sep, "/")
                _validate_git_ref_name("refs/" + rel)
                raw_ref = read_regular_bytes(ffull)
                _validate_git_ref_content(raw_ref, f".git/refs/{rel}")

    # Global walk over entire .git tree: zero symlinks, unreadable subtrees, non-regular files, or Python files
    for cur_dir, subdirs, files in os.walk(git_dir_path, topdown=True, onerror=_raise_walk_error, followlinks=False):
        subdirs.sort()
        files.sort()
        for dname in subdirs:
            dfull = os.path.join(cur_dir, dname)
            dst = os.lstat(dfull)
            require(not stat.S_ISLNK(dst.st_mode) and stat.S_ISDIR(dst.st_mode), f"Symlink dir rejected in .git: {dfull}")
        for fname in files:
            ffull = os.path.join(cur_dir, fname)
            fst = os.lstat(ffull)
            require(not stat.S_ISLNK(fst.st_mode) and stat.S_ISREG(fst.st_mode), f"Non-regular file rejected in .git: {ffull}")
            low = fname.lower()
            require(
                not (low.endswith(".py") or low.endswith(".pyc") or low.endswith(".pyo")),
                f"Python file rejected inside .git: {ffull}",
            )


def validate_png_bytes(raw_bytes, *, max_bytes=MAX_PNG_BYTES, require_pillow=False):
    """Full structural PNG validation plus Pillow verify/load/palette bounds check."""
    require(isinstance(raw_bytes, (bytes, bytearray)), "PNG data must be bytes")
    raw = bytes(raw_bytes)
    require(len(raw) >= 33, "PNG data too short")
    if max_bytes is not None:
        require(len(raw) <= max_bytes, f"PNG exceeds size limit ({len(raw)} > {max_bytes} bytes)")
    require(raw[:8] == b"\x89PNG\r\n\x1a\n", "Invalid PNG magic header")

    pos = 8
    seen_ihdr = False
    seen_plte = False
    seen_idat = False
    idat_closed = False
    seen_iend = False
    idat_parts = []
    width = 0
    height = 0
    bit_depth = 0
    color_type = 0
    interlace_method = 0
    palette_entries = 0

    while pos < len(raw):
        require(pos + 12 <= len(raw), "Truncated PNG chunk header")
        length = struct.unpack(">I", raw[pos:pos + 4])[0]
        require(length <= 0x7FFFFFFF, "PNG chunk length exceeds 2^31 - 1")
        require(pos + 12 + length <= len(raw), "Truncated PNG chunk payload")
        ctype = raw[pos + 4:pos + 8]
        for b in ctype:
            require((65 <= b <= 90) or (97 <= b <= 122), f"Invalid PNG chunk type bytes: {ctype!r}")
        cdata = raw[pos + 8:pos + 8 + length]
        crc_stored = struct.unpack(">I", raw[pos + 8 + length:pos + 12 + length])[0]
        crc_calc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
        require(crc_calc == crc_stored, f"PNG CRC32 mismatch in chunk {ctype.decode('ascii')}")

        is_critical = (ctype[0] & 0x20) == 0
        if is_critical:
            require(ctype in _PNG_CRITICAL_KNOWN, f"Unknown critical PNG chunk: {ctype.decode('ascii')}")

        if not seen_ihdr:
            require(ctype == b"IHDR", f"First PNG chunk must be IHDR, got {ctype.decode('ascii')}")
            require(length == 13, f"IHDR chunk must be 13 bytes, got {length}")
            width, height, bit_depth, color_type, comp_m, filt_m, interlace_method = struct.unpack(">IIBBBBB", cdata)
            require(1 <= width <= 16384 and 1 <= height <= 16384, f"Invalid PNG dimensions: {width}x{height}")
            require(color_type in _PNG_COLOR_BIT_DEPTHS, f"Invalid PNG color type: {color_type}")
            require(bit_depth in _PNG_COLOR_BIT_DEPTHS[color_type], f"Invalid bit depth {bit_depth} for color type {color_type}")
            require(comp_m == 0, f"Unsupported PNG compression method: {comp_m}")
            require(filt_m == 0, f"Unsupported PNG filter method: {filt_m}")
            require(interlace_method in (0, 1), f"Unsupported PNG interlace method: {interlace_method}")
            seen_ihdr = True
        else:
            require(ctype != b"IHDR", "Duplicate IHDR chunk rejected")
            if ctype == b"PLTE":
                require(not seen_plte, "Duplicate PLTE chunk rejected")
                require(not seen_idat, "PLTE chunk after IDAT rejected")
                require(color_type not in (0, 4), "PLTE chunk forbidden on grayscale PNG")
                require(length >= 3 and length % 3 == 0 and length <= 3 * 256, f"Invalid PLTE length: {length}")
                if color_type == 3:
                    require(length <= 3 * (1 << bit_depth), f"PLTE length {length} exceeds indexed depth cap")
                palette_entries = length // 3
                seen_plte = True
            elif ctype == b"IDAT":
                require(not idat_closed, "Non-contiguous IDAT chunks rejected")
                seen_idat = True
                idat_parts.append(cdata)
            elif ctype == b"IEND":
                require(length == 0, f"IEND chunk must be empty, got {length} bytes")
                require(pos + 12 + length == len(raw), "Trailing bytes after PNG IEND chunk rejected")
                seen_iend = True
                if seen_idat:
                    idat_closed = True
            else:
                if seen_idat:
                    idat_closed = True

        pos += 12 + length

    require(seen_ihdr and seen_iend and seen_idat, "PNG missing required IHDR/IDAT/IEND chunks")
    if color_type == 3:
        require(seen_plte, "Indexed-color PNG missing required PLTE chunk")

    bpp = _PNG_CHANNELS[color_type] * bit_depth
    pass_specs = []
    if interlace_method == 0:
        row_bytes = (width * bpp + 7) // 8
        pass_specs.append((height, row_bytes))
    else:
        adam7 = (
            (0, 0, 8, 8),
            (4, 0, 8, 8),
            (0, 4, 4, 8),
            (2, 0, 4, 4),
            (0, 2, 2, 4),
            (1, 0, 2, 2),
            (0, 1, 1, 2),
        )
        for x0, y0, dx, dy in adam7:
            pw = (width - x0 + dx - 1) // dx if width > x0 else 0
            ph = (height - y0 + dy - 1) // dy if height > y0 else 0
            if pw > 0 and ph > 0:
                pass_specs.append((ph, (pw * bpp + 7) // 8))

    expected_len = sum(ph * (1 + rb) for ph, rb in pass_specs)
    idat_stream = b"".join(idat_parts)
    dobj = zlib.decompressobj()
    try:
        decompressed = dobj.decompress(idat_stream, expected_len + 1)
        tail = dobj.flush()
    except zlib.error as exc:
        raise ValueError(f"PNG zlib decompression failed: {exc}") from exc

    require(dobj.eof, "PNG zlib stream incomplete (eof=False)")
    require(dobj.unused_data == b"", "PNG zlib stream has trailing unused_data")
    require(dobj.unconsumed_tail == b"", "PNG zlib stream exceeded expected decompressed length")
    raw_scanlines = decompressed + tail
    require(
        len(raw_scanlines) == expected_len,
        f"PNG decompressed scanline length mismatch: {len(raw_scanlines)} != {expected_len}",
    )

    offset = 0
    for ph, rb in pass_specs:
        stride = 1 + rb
        for _ in range(ph):
            filt = raw_scanlines[offset]
            require(filt in (0, 1, 2, 3, 4), f"Invalid PNG scanline filter byte: {filt}")
            offset += stride

    pil_image = None
    try:
        from PIL import Image as _PILImage
        pil_image = _PILImage
    except ImportError:
        if require_pillow:
            raise ValueError("Pillow is required for PNG validation but is not installed")

    if pil_image is not None:
        try:
            with pil_image.open(io.BytesIO(raw)) as im_check:
                im_check.verify()
            with pil_image.open(io.BytesIO(raw)) as im_load:
                im_load.load()
                require(im_load.size == (width, height), "Pillow dimensions disagree with IHDR")
                if color_type == 3:
                    require(im_load.mode == "P", f"Expected palette mode 'P', got {im_load.mode!r}")
                    for pix in im_load.getdata():
                        require(
                            type(pix) is int and 0 <= pix < palette_entries,
                            f"Palette index out of bounds: {pix}",
                        )
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Pillow PNG validation failed: {exc}") from exc

    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "bytes": len(raw),
    }


def collect_repo_protected_inodes(repo_root, *, exclude_canonical_png=False):
    """Collect (st_dev, st_ino) for all repository files (including .git/) to block hardlink overwrites."""
    root = resolve_safe_path(repo_root, expect="dir")
    canonical_png_rel = "figures/spectrum.png"
    inodes = set()
    for cur_dir, subdirs, files in os.walk(root, topdown=True, onerror=_raise_walk_error, followlinks=False):
        subdirs.sort()
        files.sort()
        for fname in files:
            full = os.path.join(cur_dir, fname)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if exclude_canonical_png and rel == canonical_png_rel:
                continue
            st = os.lstat(full)
            inodes.add((st.st_dev, st.st_ino))
    return inodes


def validate_release_integrity(
    repo_root,
    *,
    bytes_cache,
    allow_missing_canonical_png=False,
    require_pillow_for_png=False,
):
    """Validate repo inventory, .git, .zenodo.json, SHA256SUMS, pinned immutable digests, and PNG."""
    root = resolve_safe_path(repo_root, expect="dir")
    discovered_files = set()
    discovered_dirs = set()

    # Check top-level entries first to inspect .git strictly before walking the rest
    try:
        top_names = sorted(os.listdir(root))
    except OSError as exc:
        raise ValueError(f"Cannot list repository root: {exc}") from exc

    if ".git" in top_names:
        validate_git_dir(os.path.join(root, ".git"))

    for cur_dir, subdirs, files in os.walk(root, topdown=True, onerror=_raise_walk_error, followlinks=False):
        subdirs.sort()
        files.sort()
        if cur_dir == root and ".git" in subdirs:
            subdirs.remove(".git")
        for dname in subdirs:
            require(
                unicodedata.normalize("NFC", dname).lower() != ".git",
                f"Unexpected nested .git directory: {os.path.join(cur_dir, dname)}",
            )
            dfull = os.path.join(cur_dir, dname)
            dst = os.lstat(dfull)
            require(not stat.S_ISLNK(dst.st_mode) and stat.S_ISDIR(dst.st_mode), f"Symlink directory rejected: {dfull}")
            rel_d = os.path.relpath(dfull, root).replace(os.sep, "/")
            discovered_dirs.add(rel_d)
        for fname in files:
            ffull = os.path.join(cur_dir, fname)
            fst = os.lstat(ffull)
            require(not stat.S_ISLNK(fst.st_mode) and stat.S_ISREG(fst.st_mode), f"Non-regular or symlink file rejected: {ffull}")
            rel_f = os.path.relpath(ffull, root).replace(os.sep, "/")
            discovered_files.add(rel_f)

    expected_dirs = set(EXPECTED_REPO_DIRS)
    if allow_missing_canonical_png and "figures" not in discovered_dirs:
        expected_dirs.discard("figures")
    surplus_dirs = discovered_dirs - expected_dirs
    missing_dirs = expected_dirs - discovered_dirs
    require(not surplus_dirs, f"Surplus repository directories detected: {sorted(surplus_dirs)}")
    require(not missing_dirs, f"Missing repository directories: {sorted(missing_dirs)}")

    expected_all_files = set(EXPECTED_MANIFEST_FILES) | {"SHA256SUMS"}
    canonical_png_present = "figures/spectrum.png" in discovered_files
    if allow_missing_canonical_png and not canonical_png_present:
        expected_all_files.discard("figures/spectrum.png")

    surplus_files = discovered_files - expected_all_files
    missing_files = expected_all_files - discovered_files
    require(not surplus_files, f"Surplus repository files detected: {sorted(surplus_files)}")
    require(not missing_files, f"Missing repository files: {sorted(missing_files)}")

    # Validate .zenodo.json via bytes_cache
    zenodo_raw = read_regular_bytes(
        os.path.join(root, ".zenodo.json"),
        bytes_cache=bytes_cache,
        cache_key=".zenodo.json",
    )
    validate_zenodo_metadata(zenodo_raw)

    # Validate SHA256SUMS strict sorted LF-only format and exact file set
    sums_raw = read_regular_bytes(
        os.path.join(root, "SHA256SUMS"),
        bytes_cache=bytes_cache,
        cache_key="SHA256SUMS",
    )
    sums_text = decode_strict_utf8_text(sums_raw, require_trailing_lf=True, label="SHA256SUMS")
    sums_lines = sums_text[:-1].split("\n")
    require(len(sums_lines) >= 1, "SHA256SUMS must not be empty")

    manifest = {}
    manifest_order = []
    for idx, line in enumerate(sums_lines, start=1):
        m = _SHA256_LINE_RE.fullmatch(line)
        require(m is not None, f"SHA256SUMS malformed entry on line {idx}")
        digest, rel_path = m.group(1), m.group(2)
        require(not rel_path.startswith("/") and not rel_path.endswith("/"), f"SHA256SUMS invalid path on line {idx}")
        require(not rel_path.startswith("./"), f"SHA256SUMS leading './' rejected on line {idx}")
        parts = rel_path.split("/")
        require(all(p not in ("", ".", "..") for p in parts), f"SHA256SUMS unsafe path component on line {idx}")
        require(rel_path not in manifest, f"SHA256SUMS duplicate path: {rel_path}")
        manifest[rel_path] = digest
        manifest_order.append(rel_path)

    require(manifest_order == sorted(manifest_order), "SHA256SUMS entries are not strictly sorted")
    require("SHA256SUMS" not in manifest, "SHA256SUMS must not list itself")
    require(
        frozenset(manifest.keys()) == EXPECTED_MANIFEST_FILES,
        "SHA256SUMS file set does not match exact expected repository file set",
    )

    # Verify every file's SHA-256 against SHA256SUMS using single-read bytes_cache
    for rel_path in manifest_order:
        if rel_path == "figures/spectrum.png" and allow_missing_canonical_png and not canonical_png_present:
            continue
        raw = read_regular_bytes(
            os.path.join(root, rel_path),
            bytes_cache=bytes_cache,
            cache_key=rel_path,
        )
        actual = hashlib.sha256(raw).hexdigest()
        require(
            actual == manifest[rel_path],
            f"SHA256SUMS mismatch for {rel_path}: expected {manifest[rel_path]}, got {actual}",
        )

    # Verify every pinned immutable release file digest (immune to local SHA256SUMS refresh)
    for rel_path, expected_digest in sorted(IMMUTABLE_RELEASE_SHA256.items()):
        if rel_path == "figures/spectrum.png" and allow_missing_canonical_png and not canonical_png_present:
            continue
        raw = read_regular_bytes(
            os.path.join(root, rel_path),
            bytes_cache=bytes_cache,
            cache_key=rel_path,
        )
        actual = hashlib.sha256(raw).hexdigest()
        require(
            actual == expected_digest,
            f"Pinned immutable digest mismatch for {rel_path}: expected {expected_digest}, got {actual}",
        )

    png_info = None
    if canonical_png_present:
        png_raw = read_regular_bytes(
            os.path.join(root, "figures/spectrum.png"),
            bytes_cache=bytes_cache,
            cache_key="figures/spectrum.png",
        )
        png_info = validate_png_bytes(png_raw, require_pillow=require_pillow_for_png)

    return {
        "manifest_count": len(manifest),
        "immutable_count": len(IMMUTABLE_RELEASE_SHA256),
        "canonical_png_present": canonical_png_present,
        "png_info": png_info,
    }


def _check_no_git_component(comp, label):
    nfc = unicodedata.normalize("NFC", comp).lower()
    nfd = unicodedata.normalize("NFD", comp).lower()
    require(nfc != ".git" and nfd != ".git", f"Refusing output path containing .git component ({label})")


def _norm_comp(comp):
    return unicodedata.normalize("NFC", comp).lower()


class BoundOutputPlan:
    """Validated and dir_fd-bound output directory target for atomic file publication."""

    def __init__(
        self,
        *,
        anc_fd,
        anc_dev_ino,
        existing_ancestor,
        pending_tail,
        target_filename,
        is_canonical,
        protected_inodes,
        display_path,
    ):
        self.anc_fd = anc_fd
        self.anc_dev_ino = anc_dev_ino
        self.existing_ancestor = existing_ancestor
        self.pending_tail = list(pending_tail)
        self.target_filename = target_filename
        self.is_canonical = is_canonical
        self.protected_inodes = protected_inodes
        self.display_path = display_path

    def close(self):
        if self.anc_fd is not None:
            fd = self.anc_fd
            self.anc_fd = None
            os.close(fd)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def verify_bound_ancestor(self):
        require(self.anc_fd is not None, "Bound ancestor fd is closed")
        st_fd = os.fstat(self.anc_fd)
        require(stat.S_ISDIR(st_fd.st_mode), "Bound ancestor fd is no longer a directory")
        require(
            (st_fd.st_dev, st_fd.st_ino) == self.anc_dev_ino,
            "Bound ancestor directory identity changed",
        )

    def check_existing_target_safe(self, dir_fd):
        """Ensure any existing target file (or case/Unicode alias) is a non-symlink non-protected regular file."""
        target_norm = _norm_comp(self.target_filename)
        try:
            st_direct = os.lstat(self.target_filename, dir_fd=dir_fd)
        except FileNotFoundError:
            st_direct = None
        if st_direct is not None:
            require(
                not stat.S_ISLNK(st_direct.st_mode) and stat.S_ISREG(st_direct.st_mode),
                f"Existing target {self.target_filename!r} is not a regular non-symlink file",
            )
            require(
                (st_direct.st_dev, st_direct.st_ino) not in self.protected_inodes,
                f"Existing target {self.target_filename!r} is hardlinked to a protected repository file",
            )

        # Also inspect actual directory entries for case/Unicode aliases
        dup_fd = os.dup(dir_fd)
        try:
            names = os.listdir(dup_fd)
        finally:
            os.close(dup_fd)
        for name in names:
            if _norm_comp(name) == target_norm:
                st_alias = os.lstat(name, dir_fd=dir_fd)
                require(
                    not stat.S_ISLNK(st_alias.st_mode) and stat.S_ISREG(st_alias.st_mode),
                    f"Existing target alias {name!r} is not a regular non-symlink file",
                )
                require(
                    (st_alias.st_dev, st_alias.st_ino) not in self.protected_inodes,
                    f"Existing target alias {name!r} is hardlinked to a protected repository file",
                )

    def publish_bytes_atomic(self, payload):
        """Create pending tail dirs via dir_fd, stage with O_EXCL, fsync, and os.replace atomically."""
        require(isinstance(payload, (bytes, bytearray)), "Payload must be bytes")
        data = bytes(payload)
        self.verify_bound_ancestor()

        dir_flags = (
            os.O_RDONLY
            | os.O_DIRECTORY
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_CLOEXEC", 0)
        )
        cur_fd = self.anc_fd
        owned_fds = []
        try:
            for comp in self.pending_tail:
                _check_no_git_component(comp, "pending_tail")
                try:
                    os.mkdir(comp, 0o755, dir_fd=cur_fd)
                except FileExistsError:
                    pass
                nxt_fd = os.open(comp, dir_flags, dir_fd=cur_fd)
                owned_fds.append(nxt_fd)
                st_nxt = os.fstat(nxt_fd)
                require(stat.S_ISDIR(st_nxt.st_mode), f"Pending tail component {comp!r} is not a directory")
                cur_fd = nxt_fd

            self.check_existing_target_safe(cur_fd)

            stage_flags = (
                os.O_WRONLY
                | os.O_CREAT
                | os.O_EXCL
                | getattr(os, "O_NOFOLLOW", 0)
                | getattr(os, "O_CLOEXEC", 0)
            )
            tmp_name = f".{self.target_filename}.{os.getpid()}.{secrets.token_hex(8)}.tmp"
            tmp_fd = os.open(tmp_name, stage_flags, 0o644, dir_fd=cur_fd)
            try:
                view = memoryview(data)
                written = 0
                while written < len(view):
                    n = os.write(tmp_fd, view[written:])
                    require(n > 0, "Short write while staging output file")
                    written += n
                os.fsync(tmp_fd)
            except Exception:
                os.close(tmp_fd)
                try:
                    os.unlink(tmp_name, dir_fd=cur_fd)
                except OSError:
                    pass
                raise
            os.close(tmp_fd)

            try:
                os.replace(tmp_name, self.target_filename, src_dir_fd=cur_fd, dst_dir_fd=cur_fd)
            except Exception:
                try:
                    os.unlink(tmp_name, dir_fd=cur_fd)
                except OSError:
                    pass
                raise
        finally:
            for fd in reversed(owned_fds):
                os.close(fd)


def plan_and_bind_output_dir(
    raw_out_dir,
    *,
    repo_root,
    canonical_rel_dir="figures",
    target_filename="spectrum.png",
    base_dir=None,
):
    """Validate raw output directory path, bind existing ancestor dir_fd, and enforce containment/alias safety."""
    root = resolve_safe_path(repo_root, expect="dir")
    require(isinstance(raw_out_dir, str) and raw_out_dir != "", "Output directory must be a non-empty string")
    validate_strict_text_str(raw_out_dir, label="output_dir")

    if raw_out_dir.startswith("/"):
        cur = "/"
        rest = raw_out_dir.lstrip("/")
    else:
        raw_base = os.getcwd() if base_dir is None else base_dir
        cur = resolve_safe_path(raw_base, expect="dir")
        rest = raw_out_dir

    parts = [p for p in rest.split("/") if p != ""]
    existing_ancestor = None
    pending_tail = []

    for comp in parts:
        if existing_ancestor is None:
            if comp == ".":
                st_cur = os.lstat(cur)
                require(
                    not stat.S_ISLNK(st_cur.st_mode) and stat.S_ISDIR(st_cur.st_mode),
                    f"Cannot traverse '.' on non-directory in output path: {raw_out_dir}",
                )
                continue
            if comp == "..":
                st_cur = os.lstat(cur)
                require(
                    not stat.S_ISLNK(st_cur.st_mode) and stat.S_ISDIR(st_cur.st_mode),
                    f"Cannot traverse '..' on non-directory in output path: {raw_out_dir}",
                )
                cur = os.path.dirname(cur)
                continue

            _check_no_git_component(comp, "output path")
            st_cur = os.lstat(cur)
            require(
                not stat.S_ISLNK(st_cur.st_mode) and stat.S_ISDIR(st_cur.st_mode),
                f"Cannot descend from non-directory in output path: {raw_out_dir}",
            )
            nxt = "/" + comp if cur == "/" else cur + "/" + comp
            try:
                st_nxt = os.lstat(nxt)
            except FileNotFoundError:
                existing_ancestor = cur
                pending_tail.append(comp)
                continue

            mac_resolved = _is_macos_system_symlink(cur, comp, st_nxt.st_mode)
            if mac_resolved is not None:
                cur = mac_resolved
                continue

            require(not stat.S_ISLNK(st_nxt.st_mode), f"Symlink rejected in output path: {raw_out_dir}")
            require(stat.S_ISDIR(st_nxt.st_mode), f"Non-directory component rejected in output path: {raw_out_dir}")
            cur = nxt
        else:
            require(comp not in (".", ".."), f"Dot traversal after missing directory rejected: {raw_out_dir}")
            _check_no_git_component(comp, "pending output tail")
            pending_tail.append(comp)

    if existing_ancestor is None:
        existing_ancestor = cur

    # Reject any .git component anywhere in existing ancestor path as well
    for comp in existing_ancestor.split("/"):
        if comp:
            _check_no_git_component(comp, "existing ancestor")

    # Determine repo containment using os.path.samefile ancestor walk
    anc_walk = existing_ancestor
    rel_from_repo = None
    walk_comps = []
    while True:
        if os.path.samefile(anc_walk, root):
            rel_from_repo = list(reversed(walk_comps)) + list(pending_tail)
            break
        parent = os.path.dirname(anc_walk)
        if parent == anc_walk:
            break
        walk_comps.append(os.path.basename(anc_walk))
        anc_walk = parent

    canonical_parts = [p for p in canonical_rel_dir.split("/") if p]
    canonical_norm = [_norm_comp(p) for p in canonical_parts]
    is_canonical = False

    if rel_from_repo is not None:
        rel_norm = [_norm_comp(p) for p in rel_from_repo]
        require(
            rel_norm == canonical_norm,
            f"Refusing non-canonical in-repository output directory: {raw_out_dir}",
        )
        is_canonical = True
        # Normalize canonical output target to exact canonical directory & filename
        canonical_abs_dir = os.path.join(root, *canonical_parts)
        try:
            st_can = os.lstat(canonical_abs_dir)
            require(
                not stat.S_ISLNK(st_can.st_mode) and stat.S_ISDIR(st_can.st_mode),
                f"Canonical directory is invalid: {canonical_abs_dir}",
            )
            existing_ancestor = canonical_abs_dir
            pending_tail = []
        except FileNotFoundError:
            existing_ancestor = root
            pending_tail = list(canonical_parts)

    # Bind existing ancestor via O_RDONLY | O_DIRECTORY | O_NOFOLLOW
    dir_flags = (
        os.O_RDONLY
        | os.O_DIRECTORY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    st_anc_pre = os.lstat(existing_ancestor)
    require(
        not stat.S_ISLNK(st_anc_pre.st_mode) and stat.S_ISDIR(st_anc_pre.st_mode),
        f"Existing ancestor is not a non-symlink directory: {existing_ancestor}",
    )
    anc_fd = os.open(existing_ancestor, dir_flags)
    try:
        st_anc_fd = os.fstat(anc_fd)
        require(stat.S_ISDIR(st_anc_fd.st_mode), "Bound ancestor is not a directory")
        require(
            (st_anc_fd.st_dev, st_anc_fd.st_ino) == (st_anc_pre.st_dev, st_anc_pre.st_ino),
            "Ancestor directory changed during bind",
        )
        protected_inodes = collect_repo_protected_inodes(
            root,
            exclude_canonical_png=is_canonical,
        )
        display_dir = (
            existing_ancestor
            if not pending_tail
            else os.path.join(existing_ancestor, *pending_tail)
        )
        plan = BoundOutputPlan(
            anc_fd=anc_fd,
            anc_dev_ino=(st_anc_fd.st_dev, st_anc_fd.st_ino),
            existing_ancestor=existing_ancestor,
            pending_tail=pending_tail,
            target_filename=target_filename,
            is_canonical=is_canonical,
            protected_inodes=protected_inodes,
            display_path=os.path.join(display_dir, target_filename),
        )
        if not pending_tail:
            plan.check_existing_target_safe(anc_fd)
        return plan
    except Exception:
        os.close(anc_fd)
        raise
