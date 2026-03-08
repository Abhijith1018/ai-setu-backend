# 🌉 AI-Setu: The Zero-UI Voice Guardian for Bharat

> **Empowering rural economies with airgapped, real-time AI translation and active contract enforcement over standard cellular networks.**

![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)
![Bedrock](https://img.shields.io/badge/Amazon_Bedrock-Claude_3.5-4B275F?style=for-the-badge)
![Twilio](https://img.shields.io/badge/Twilio-WebSockets-F22F46?style=for-the-badge&logo=twilio&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)

## ⚠️ Note to Evaluators: Why There is No "Live Web URL"
**AI-Setu is a "Zero-UI" application.** We designed this solution specifically for rural farmers and artisans who face massive digital friction when forced to download apps, create accounts, or navigate complex web dashboards. 

Therefore, **AI-Setu exists entirely inside a standard phone call.** There is no website for the end-user to visit. Our architecture intercepts a live cellular call via Twilio WebSockets, processes the audio through an AWS serverless AI pipeline, and speaks back to the users. 

To evaluate this project, please refer to the architecture diagram, the demo video linked in our submission, or follow the local setup instructions below to dial into the live AI-Setu telephony bridge.

---

## 🛑 The Problem
Millions of rural producers face two massive hurdles in the digital economy:
1. **Language Barriers:** Inability to negotiate with city/state-level buyers due to dialect differences.
2. **Market Exploitation:** Predatory pricing, aggressive negotiation tactics, and broken verbal agreements that leave no legal footprint.

## 💡 Our Solution
**AI-Setu** is an airgapped, real-time translation and protection system. It acts as a middleman inside the phone call. When a Hindi-speaking buyer calls a Telugu-speaking farmer, AI-Setu translates the conversation in real-time, bi-directionally, while actively monitoring the intent of the conversation to protect the vulnerable party.

### The 3 Core Pillars of AI-Setu:
1. 🕵️‍♂️ **The Whisperer (RAG Workflow):** The AI queries live government e-NAM crop prices from Amazon DynamoDB. If a buyer lowballs the farmer, the AI privately "whispers" a warning into the farmer's ear in their native language.
2. 🛡️ **Sentiment Shield:** Using foundation models, the system detects aggressive, manipulative, or threatening acoustic tones and text. It automatically pauses the translation to coach the user to remain calm and hold their price.
3. 📜 **Ledger-Lock:** When the AI detects a finalized verbal handshake ("Deal for 10 quintals of wheat at ₹2300"), it automatically extracts the entities, generates a bilingual HTML/PDF receipt, stores it immutably in Amazon S3, and fires an SMS receipt to both parties via Amazon SNS.

---

## 🏗️ Architecture & AWS Integration

Our architecture is 100% cloud-native, utilizing an event-driven pipeline optimized for ultra-low latency voice processing.

* **Telephony Ingestion:** Twilio WebSockets stream raw, bi-directional `mu-law` audio packets from standard cellular phones to our backend.
* **Backend "Traffic Cop":** A Python FastAPI service routes the isolated audio streams. *(Note: Prototyped using Kiro IDE's AI agents for rapid spec-driven development).*
* **The AI Pipeline:**
  * **Amazon Transcribe (Streaming):** Converts the live audio bytes into text in real-time.
  * **Amazon Bedrock (Anthropic Claude 3.5 Sonnet):** Acts as the core reasoning engine. It parses the transcript for intents, executes the Whisperer/Shield logic, and triggers Ledger-Lock.
  * **Amazon Translate:** Handles the cross-dialect conversion (e.g., Hindi ↔ Telugu).
  * **Amazon Polly:** Synthesizes the neural voice response and streams it back down the Twilio WebSocket.
* **Storage & Delivery:** Amazon DynamoDB (Market Data), Amazon S3 (Receipt Storage), Amazon SNS (SMS Delivery).

---
**📂 Code Navigation:** The core routing logic, Twilio WebSocket integration, and AWS service invocations are located in **`server.js`** inside the Twilio integration folder.
## ⚙️ How to Run Locally (For Judges/Evaluators)

Since this relies on live telephony, you can spin up the environment locally using Ngrok.

**1. Clone & Install**
```bash
git clone [https://github.com/yourusername/ai-setu.git](https://github.com/yourusername/ai-setu.git)
cd ai-setu
pip install -r requirements.txt
