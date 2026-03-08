# Demo Deployment Guide for Evaluators

## Option 1: Host Demo Page (Recommended for Submission)

### Quick Deploy to Vercel/Netlify (Free)

1. **Upload to GitHub**:
   ```bash
   cd demo-page
   git init
   git add .
   git commit -m "AI-Setu demo page"
   git push origin main
   ```

2. **Deploy to Vercel** (Easiest):
   - Go to [vercel.com](https://vercel.com)
   - Click "Import Project"
   - Connect your GitHub repo
   - Deploy!
   - Get URL: `https://ai-setu-demo.vercel.app`

3. **Deploy to Netlify**:
   - Go to [netlify.com](https://netlify.com)
   - Drag and drop `demo-page` folder
   - Get URL: `https://ai-setu-demo.netlify.app`

### What Evaluators Will See:
- ✅ Professional demo page
- ✅ System architecture diagram
- ✅ Performance metrics
- ✅ Technology stack
- ✅ Video demonstration (you need to record and upload)
- ✅ Contact information

---

## Option 2: Record Demo Video

### What to Record:

1. **Setup Shot** (10 seconds):
   - Show both phones side by side
   - Show server running in terminal

2. **Demo Flow** (2 minutes):
   - Visit `http://localhost:3000/start`
   - Both phones ring
   - Answer both calls
   - **Caller A speaks Hindi**: "नमस्ते, मैं एक किसान हूं"
   - Wait 15 seconds
   - **Caller B hears English**: "Hello, I am a farmer"
   - **Caller B speaks English**: "What is your price?"
   - Wait 15 seconds
   - **Caller A hears Hindi**: "आपकी कीमत क्या है?"

3. **Server Logs** (30 seconds):
   - Show terminal with timing logs
   - Highlight translation pipeline steps

### Upload Video:
- YouTube (unlisted): `https://youtu.be/YOUR_VIDEO_ID`
- Google Drive: `https://drive.google.com/file/d/YOUR_FILE_ID`
- Loom: `https://loom.com/share/YOUR_VIDEO_ID`

### Update Demo Page:
Replace the video placeholder in `demo-page/index.html`:
```html
<iframe 
    width="100%" 
    height="100%" 
    src="https://www.youtube.com/embed/YOUR_VIDEO_ID" 
    frameborder="0" 
    allowfullscreen>
</iframe>
```

---

## Option 3: Live Demo Session

### Schedule a Live Demo:

1. **Setup Zoom/Google Meet**
2. **Share Screen**
3. **Run Demo Live**:
   ```bash
   cd twilio-integration
   node server.js
   ```
4. **Show Both Phones**:
   - Use phone camera to show both devices
   - Demonstrate bidirectional translation

### Demo Script:
Follow `DEMO_SCRIPT_COMPLETE.md` exactly

---

## Option 4: Deploy Full System (Advanced)

### Deploy to AWS Lambda + API Gateway:

1. **Package Lambda Function**:
   ```bash
   cd twilio-integration
   zip -r function.zip .
   ```

2. **Create Lambda Function**:
   - Runtime: Node.js 18.x
   - Upload `function.zip`
   - Set environment variables from `.env`

3. **Create API Gateway**:
   - WebSocket API
   - Route: `/stream/{callerId}`
   - Integration: Lambda function

4. **Update Twilio Webhooks**:
   - Use API Gateway URL instead of ngrok

### Cost Warning:
- AWS Lambda: ~$0.20 per 1M requests
- API Gateway: ~$1.00 per 1M messages
- Transcribe: ~$0.024 per minute
- **Estimated cost for demo**: $5-10

---

## Recommended Submission Package

### For Evaluators, Provide:

1. **Demo Page URL** (Option 1):
   ```
   https://ai-setu-demo.vercel.app
   ```

2. **Video Demonstration** (Option 2):
   ```
   https://youtu.be/YOUR_VIDEO_ID
   ```

3. **GitHub Repository**:
   ```
   https://github.com/yourusername/ai-setu
   ```

4. **Documentation**:
   - `SUBMISSION_README.md` - Complete overview
   - `DEMO_SCRIPT_COMPLETE.md` - Demo instructions
   - `HINDI_ENGLISH_DEMO_READY.md` - Setup guide

5. **Contact for Live Demo**:
   ```
   Email: your.email@example.com
   Phone: +91XXXXXXXXXX
   Available: [Your availability]
   ```

---

## Quick Start for Local Testing

If evaluators want to run locally:

```bash
# 1. Clone repository
git clone https://github.com/yourusername/ai-setu
cd ai-setu

# 2. Install dependencies
cd twilio-integration
npm install

# 3. Configure .env file
# (Provide AWS credentials and Twilio credentials)

# 4. Start server
node server.js

# 5. Start ngrok
ngrok http 3000

# 6. Update NGROK_DOMAIN in server.js

# 7. Visit http://localhost:3000/start
```

---

## What to Include in Submission

### Required Files:
- ✅ `demo-page/index.html` - Demo page
- ✅ `SUBMISSION_README.md` - Project overview
- ✅ `DEMO_SCRIPT_COMPLETE.md` - Demo script
- ✅ `twilio-integration/server.js` - Main code
- ✅ Video demonstration (uploaded)

### Optional Files:
- Source code (GitHub)
- Architecture diagrams
- Performance benchmarks
- Future roadmap

---

## Submission Checklist

- [ ] Demo page deployed and accessible
- [ ] Video recorded and uploaded
- [ ] Video embedded in demo page
- [ ] GitHub repository public
- [ ] README.md updated with demo URL
- [ ] Contact information added
- [ ] All credentials removed from code
- [ ] .env.example provided
- [ ] Documentation complete
- [ ] Demo tested end-to-end

---

## Example Submission Text

```
Project: AI-Setu - Real-Time Bidirectional Translation System

Working Prototype Link: https://ai-setu-demo.vercel.app

Video Demonstration: https://youtu.be/YOUR_VIDEO_ID

GitHub Repository: https://github.com/yourusername/ai-setu

Description:
AI-Setu enables real-time bidirectional translation between Hindi and English 
speakers over phone calls using AWS services (Transcribe, Translate, Polly) 
and Twilio. The system processes audio in ~15 seconds with 7-second buffering 
for optimal quality.

Key Features:
- Real-time Hindi ↔ English translation
- WebSocket-based audio streaming
- AWS-powered translation pipeline
- Twilio voice integration

Technology Stack:
Node.js, AWS Transcribe, AWS Translate, AWS Polly, AWS S3, Twilio, WebSocket

Contact for Live Demo:
Email: your.email@example.com
Phone: +91XXXXXXXXXX
```

---

## Tips for Evaluators

1. **Best Experience**: Watch the video demonstration first
2. **Interactive**: Visit the demo page for architecture details
3. **Deep Dive**: Clone GitHub repo for source code
4. **Live Demo**: Contact developer for real-time demonstration

---

**Your demo is ready for submission!** 🚀
