# Day 18: Files, Archives & Compression

**Focus**: Zip, unzip, tar, hash, encode. All file operations beyond `open()`.

## Core Modules
| Module | Use Case |
| --- | --- |
| `zipfile` | Create/read.zip archives |
| `tarfile` |.tar,.tar.gz,.tar.bz2 |
| `gzip` | Stream compression |
| `shutil` | High-level copy, move, archive |
| `hashlib` | md5, sha256 for checksums |
| `base64` | Encode/decode binary to text |

## Programs
| File | Concept | Example |
| --- | --- | --- |
| 01_zip_create.py | zipfile.ZipFile write | `python 01_zip_create.py./data out.zip` |
| 02_zip_extract.py | ZipFile extractall | `python 02_zip_extract.py out.zip./dest` |
| 03_zip_list.py | ZipFile.infolist | `python 03_zip_list.py out.zip` |
| 04_tar_create.py | tarfile open w:gz | `python 04_tar_create.py./data out.tar.gz` |
| 05_tar_extract.py | tarfile extractall | `python 05_tar_extract.py out.tar.gz./dest` |
| 06_gzip_compress.py | gzip.open | `python 06_gzip_compress.py large.log` |
| 07_gzip_decompress.py | gzip decompress | `python 07_gzip_decompress.py large.log.gz` |
| 08_hash_sha256.py | hashlib.sha256 | `python 08_hash_sha256.py file.iso` |
| 09_hash_compare.py | Compare hashes | `python 09_hash_compare.py file1 file2` |
| 10_base64_encode.py | base64.b64encode | `python 10_base64_encode.py image.png` |
| 11_base64_decode.py | base64.b64decode | `python 11_base64_decode.py encoded.txt out.png` |
| 12_shutil_copytree.py | shutil.copytree | `python 12_shutil_copytree.py src dst` |
| 13_disk_usage.py | rglob + stat | `python 13_disk_usage.py./` |
| 14_find_dupes.py | hash + defaultdict | `python 14_find_dupes.py./downloads` |
| 15_zip_append.py | ZipFile mode=a | `python 15_zip_append.py file.zip new.txt` |
