import os
import gzip
import shutil
import requests
from tqdm import tqdm

# Thư mục lưu dữ liệu
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(_PROJECT_ROOT, "data", "raw")

# Tạo thư mục nếu chưa tồn tại
os.makedirs(RAW_DIR, exist_ok=True)

# Danh sách file cần tải
FILES = {
    "Amazon_Fashion.jsonl.gz":
        "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/review_categories/Amazon_Fashion.jsonl.gz",

    "meta_Amazon_Fashion.jsonl.gz":
        "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/meta_categories/meta_Amazon_Fashion.jsonl.gz"
}


def download_file(url, save_path):
    print(f"\nDownloading: {os.path.basename(save_path)}")

    response = requests.get(url, stream=True)
    response.raise_for_status()

    total_size = int(response.headers.get("content-length", 0))

    with open(save_path, "wb") as f, tqdm(
        desc=os.path.basename(save_path),
        total=total_size,
        unit="B",
        unit_scale=True,
        unit_divisor=1024,
    ) as pbar:

        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                pbar.update(len(chunk))

    print(f"Saved: {save_path}")


def extract_gzip(gz_path):
    output_path = gz_path[:-3]

    print(f"\nExtracting: {os.path.basename(gz_path)}")

    total_size = os.path.getsize(gz_path)

    with gzip.open(gz_path, "rb") as f_in, \
         open(output_path, "wb") as f_out, \
         tqdm(
             desc=f"Extract {os.path.basename(gz_path)}",
             total=total_size,
             unit="B",
             unit_scale=True,
             unit_divisor=1024,
         ) as pbar:

        while True:
            chunk = f_in.read(1024 * 1024)  # 1 MB
            if not chunk:
                break

            f_out.write(chunk)
            pbar.update(len(chunk))

    print(f"Extracted to: {output_path}")


def main():
    print("=" * 60)
    print("Amazon Fashion Dataset Downloader")
    print("=" * 60)

    for filename, url in FILES.items():
        gz_path = os.path.join(RAW_DIR, filename)
        jsonl_path = gz_path[:-3]

        # Download
        if not os.path.exists(gz_path):
            download_file(url, gz_path)
        else:
            print(f"\nSkip download (already exists): {filename}")

        # Giải nén
        if not os.path.exists(jsonl_path):
            extract_gzip(gz_path)
        else:
            print(f"Skip extraction (already exists): {os.path.basename(jsonl_path)}")

    print("\nAll files downloaded and extracted successfully!")


if __name__ == "__main__":
    main()