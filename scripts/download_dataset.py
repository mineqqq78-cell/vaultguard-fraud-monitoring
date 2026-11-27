"""Tải PaySim chính thức. Không sinh dữ liệu thay thế khi tải lỗi."""

import hashlib
import json
import shutil
import zipfile
import pandas as pd
import requests
from ml_pipeline.config import RAW, RAW_COLUMNS, now, write_json

URL = "https://www.kaggle.com/api/v1/datasets/download/ealaxi/paysim1"


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download():
    files = list(RAW.glob("*.csv"))
    if not files:
        archive = RAW / "paysim.zip.part"
        print("Đang tải PaySim từ Kaggle...", flush=True)
        try:
            with requests.get(URL, stream=True, timeout=(30, 120)) as response:
                response.raise_for_status()
                with archive.open("wb") as output:
                    for chunk in response.iter_content(4 * 1024 * 1024):
                        output.write(chunk)
            if not zipfile.is_zipfile(archive):
                raise ValueError("Kaggle không trả về ZIP; có thể cần xác thực.")
            with zipfile.ZipFile(archive) as zipped:
                for member in zipped.infolist():
                    if member.filename.lower().endswith(".csv"):
                        # Chỉ lấy basename, không cho zip path traversal; không ghi đè raw.
                        target = RAW / member.filename.replace("\\", "/").split("/")[-1]
                        with (
                            zipped.open(member) as source,
                            target.open("xb") as destination,
                        ):
                            shutil.copyfileobj(source, destination, 4 * 1024 * 1024)
            archive.unlink()
        except (requests.RequestException, ValueError) as error:
            print(f"Tải công khai chưa thành công: {error}", flush=True)
            print(
                "Thử KaggleHub với thông tin xác thực được cấu hình an toàn...",
                flush=True,
            )
            try:
                import kagglehub

                downloaded = kagglehub.dataset_download("ealaxi/paysim1")
                for file in __import__("pathlib").Path(downloaded).rglob("*.csv"):
                    if not (RAW / file.name).exists():
                        shutil.copy2(file, RAW / file.name)
            except Exception as auth_error:
                raise RuntimeError(
                    "Cần cấu hình Kaggle: vào Settings > API > Create New Token; "
                    "lưu kaggle.json tại %USERPROFILE%/.kaggle/kaggle.json và giới hạn quyền đọc. "
                    "Hoặc đặt KAGGLE_API_TOKEN trong môi trường. Không gửi token qua chat. "
                    "Sau đó chạy lại python -m scripts.download_dataset."
                ) from auth_error
        files = list(RAW.glob("*.csv"))
    if len(files) != 1:
        raise RuntimeError("data/raw phải chứa đúng một CSV PaySim chính thức.")
    file = files[0]
    if set(pd.read_csv(file, nrows=0).columns) != set(RAW_COLUMNS):
        raise ValueError("Sai schema PaySim 11 cột.")
    metadata = {
        "dataset": "ealaxi/paysim1",
        "source_url": "https://www.kaggle.com/datasets/ealaxi/paysim1",
        "download_endpoint": URL,
        "file": file.name,
        "bytes": file.stat().st_size,
        "sha256": sha256(file),
        "verified_at": now(),
        "original_unchanged": True,
    }
    write_json(RAW / "metadata.json", metadata)
    print(json.dumps(metadata, ensure_ascii=False), flush=True)
    return file


if __name__ == "__main__":
    download()
