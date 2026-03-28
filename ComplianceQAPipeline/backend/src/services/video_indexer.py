"""
Connector : Python and Azure Video Indexer (FINAL FIXED VERSION)
"""

import os
import time
import logging
import requests
import yt_dlp
from dotenv import load_dotenv

# ✅ Load .env variables
load_dotenv()

logger = logging.getLogger("video-indexer")


class VideoIndexerService:
    def __init__(self):
        self.account_id = os.getenv("AZURE_VI_ACCOUNT_ID")
        self.location = os.getenv("AZURE_VI_LOCATION")  # should be "trial"
        self.api_key = os.getenv("AZURE_SUBSCRIPTION_ID")

        # ✅ Validate env variables
        if not self.account_id:
            raise ValueError("Missing AZURE_VI_ACCOUNT_ID")
        if not self.location:
            raise ValueError("Missing AZURE_VI_LOCATION")
        if not self.api_key:
            raise ValueError("Missing AZURE_VI_SUBSCRIPTION_KEY")

        logger.info(f"Video Indexer initialized | Location: {self.location}")

    # ✅ Get access token using API key
    def get_vi_access_token(self):
        url = f"https://api.videoindexer.ai/Auth/{self.location}/Accounts/{self.account_id}/AccessToken"

        headers = {
            "Ocp-Apim-Subscription-Key": self.api_key
        }

        params = {"allowEdit": "true"}

        response = requests.get(url, headers=headers, params=params)

        if response.status_code != 200:
            raise Exception(f"Failed to get VI token: {response.text}")

        return response.text

    # ✅ Download YouTube video
    def download_youtube_video(self, video_url, output_path="temp_audit_video.mp4"):
        logger.info(f"Downloading YouTube video: {video_url}")

        ydl_opts = {
            "format": "best",
            "outtmpl": output_path,
            "quiet": True,
            "no_warnings": True,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([video_url])

            logger.info("Download complete.")
            return output_path

        except Exception as e:
            raise Exception(f"Failed to download video: {str(e)}")

    # ✅ Upload video to Azure Video Indexer
    def upload_video(self, video_path, video_name):
        vi_token = self.get_vi_access_token()

        url = f"https://api.videoindexer.ai/{self.location}/Accounts/{self.account_id}/Videos"

        params = {
            "accessToken": vi_token,
            "name": video_name,
            "privacy": "Private",
        }

        logger.info(f"Uploading file {video_path} to Azure Video Indexer...")

        with open(video_path, "rb") as f:
            response = requests.post(url, params=params, files={"file": f})

        if response.status_code != 200:
            raise Exception(f"Azure Upload Failed: {response.text}")

        video_id = response.json().get("id")

        logger.info(f"Upload successful. Video ID: {video_id}")
        return video_id

    # ✅ Wait until processing completes
    def wait_for_processing(self, video_id):
        logger.info(f"Waiting for processing: {video_id}")

        while True:
            vi_token = self.get_vi_access_token()

            url = f"https://api.videoindexer.ai/{self.location}/Accounts/{self.account_id}/Videos/{video_id}/Index"

            response = requests.get(url, params={"accessToken": vi_token})
            data = response.json()

            state = data.get("state")

            if state == "Processed":
                logger.info("Processing complete.")
                return data

            elif state == "Failed":
                raise Exception("Video processing failed")

            elif state == "Quarantined":
                raise Exception("Video quarantined")

            logger.info(f"Status: {state}... waiting 15s")
            time.sleep(15)

    # ✅ Extract transcript + OCR
    def extract_data(self, vi_json):
        transcript_lines = []

        for v in vi_json.get("videos", []):
            for insight in v.get("insights", {}).get("transcript", []):
                transcript_lines.append(insight.get("text"))

        ocr_lines = []

        for v in vi_json.get("videos", []):
            for insight in v.get("insights", {}).get("ocr", []):
                ocr_lines.append(insight.get("text"))

        return {
            "transcript": " ".join(transcript_lines),
            "ocr_text": ocr_lines,
            "video_metadata": {
                "duration": vi_json.get("summarizedInsights", {}).get("duration"),
                "platform": "youtube"
            }
        }