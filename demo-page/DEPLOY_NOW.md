# Deploy AI-Setu Demo Page - Step by Step

## ✅ Local Server is Running!

Your demo page is currently running at: **http://localhost:8080**

Open this URL in your browser to see the demo page!

---

## 🚀 Deploy Online (Choose One Method)

### Method 1: Netlify (EASIEST - No Command Line) ⭐

1. **Go to Netlify**:
   - Visit: https://app.netlify.com/drop
   - No account needed!

2. **Drag and Drop**:
   - Open File Explorer
   - Navigate to: `C:\Users\Admin\ai-setu-backend\demo-page`
   - Drag the ENTIRE `demo-page` folder to the Netlify page
   - Wait 30 seconds

3. **Get Your URL**:
   - Netlify will give you a URL like: `https://random-name-123456.netlify.app`
   - Click "Change site name" to customize it to: `https://ai-setu-demo.netlify.app`

4. **Done!** 🎉
   - Share this URL in your submission
   - It's live forever (free)

---

### Method 2: Vercel (Command Line)

1. **Install Vercel CLI**:
   ```bash
   npm install -g vercel
   ```

2. **Deploy**:
   ```bash
   cd demo-page
   vercel
   ```

3. **Follow Prompts**:
   - Login with GitHub/Email
   - Confirm project settings
   - Get URL: `https://ai-setu-demo.vercel.app`

---

### Method 3: GitHub Pages (Static Only)

1. **Create GitHub Repository**:
   ```bash
   cd demo-page
   git init
   git add .
   git commit -m "AI-Setu demo page"
   git branch -M main
   git remote add origin https://github.com/yourusername/ai-setu-demo.git
   git push -u origin main
   ```

2. **Enable GitHub Pages**:
   - Go to repository Settings
   - Pages section
   - Source: main branch
   - Get URL: `https://yourusername.github.io/ai-setu-demo`

---

### Method 4: Render (Free Hosting)

1. **Go to Render**:
   - Visit: https://render.com
   - Sign up (free)

2. **New Web Service**:
   - Connect GitHub repo
   - Or upload files directly
   - Build command: `npm install`
   - Start command: `node server.js`

3. **Deploy**:
   - Get URL: `https://ai-setu-demo.onrender.com`

---

## 📹 Record Demo Video

While your page is deploying, record a quick demo video:

### What to Record (2 minutes):

1. **Show the System** (15 seconds):
   - Terminal with server running
   - Both phones ready

2. **Start Demo** (10 seconds):
   - Visit `http://localhost:3000/start`
   - Both phones ring
   - Answer both calls

3. **Hindi → English** (30 seconds):
   - Caller A speaks Hindi: "नमस्ते, मैं एक किसान हूं और मेरे पास गेहूं बेचने के लिए है"
   - Wait 15 seconds
   - Show Caller B hearing English translation
   - Show server logs

4. **English → Hindi** (30 seconds):
   - Caller B speaks English: "Hello, I am interested in buying wheat. What is your price?"
   - Wait 15 seconds
   - Show Caller A hearing Hindi translation
   - Show server logs

5. **Conclusion** (15 seconds):
   - Show both phones
   - Show successful translation

### Upload Video:

**Option A: YouTube**
1. Go to: https://youtube.com/upload
2. Upload video
3. Set to "Unlisted"
4. Copy link: `https://youtu.be/YOUR_VIDEO_ID`

**Option B: Google Drive**
1. Upload to Google Drive
2. Right-click → Share → Anyone with link
3. Copy link

**Option C: Loom**
1. Go to: https://loom.com
2. Record screen
3. Copy link

---

## 🎬 Add Video to Demo Page

Once you have the video URL, update `demo-page/index.html`:

Find this section (around line 200):
```html
<div class="video-placeholder">
    📹 Upload your demo video here
</div>
```

Replace with:
```html
<iframe 
    width="100%" 
    height="100%" 
    src="https://www.youtube.com/embed/YOUR_VIDEO_ID" 
    frameborder="0" 
    allowfullscreen>
</iframe>
```

Then redeploy (just drag to Netlify again)!

---

## 📝 Update Contact Information

Edit `demo-page/index.html` and update:

```html
<div class="contact-info">
    <h3>📧 Contact Information</h3>
    <p><strong>Developer:</strong> Your Name</p>
    <p><strong>Email:</strong> your.email@example.com</p>
    <p><strong>Phone:</strong> +91XXXXXXXXXX</p>
    <p><strong>GitHub:</strong> <a href="https://github.com/yourusername">github.com/yourusername</a></p>
</div>
```

---

## ✅ Submission Checklist

- [ ] Demo page deployed online
- [ ] Demo video recorded
- [ ] Video uploaded (YouTube/Drive/Loom)
- [ ] Video embedded in demo page
- [ ] Contact information updated
- [ ] Tested demo page URL
- [ ] GitHub repository created (optional)
- [ ] All credentials removed from code

---

## 📤 Final Submission Text

Copy this for your submission:

```
Project Name: AI-Setu - Real-Time Bidirectional Translation System

Working Prototype Link: https://ai-setu-demo.netlify.app
(or your deployed URL)

Video Demonstration: https://youtu.be/YOUR_VIDEO_ID

GitHub Repository: https://github.com/yourusername/ai-setu
(optional)

Description:
AI-Setu is a real-time bidirectional translation system enabling seamless 
communication between Hindi and English speakers over phone calls. The system 
uses AWS services (Transcribe, Translate, Polly) and Twilio for voice 
communication, processing audio in approximately 15 seconds with 7-second 
buffering for optimal transcription quality.

Key Features:
• Real-time Hindi ↔ English translation
• WebSocket-based audio streaming  
• AWS-powered translation pipeline (Transcribe, Translate, Polly)
• Twilio voice integration
• ~15 second end-to-end latency

Technology Stack:
Node.js, Express.js, AWS Transcribe, AWS Translate, AWS Polly, AWS S3, 
Twilio Media Streams, WebSocket

System Architecture:
Audio Input → 7s Buffer → Transcribe (8-12s) → Translate (0.2s) → 
Polly (0.5s) → S3 Upload → Twilio Playback

Performance Metrics:
• Audio Buffer: 7 seconds
• Transcription: 8-12 seconds (AWS Transcribe)
• Translation: 0.2 seconds (AWS Translate)
• Speech Synthesis: 0.5 seconds (AWS Polly)
• Total Latency: ~15 seconds per exchange

Contact for Live Demonstration:
Name: Your Name
Email: your.email@example.com
Phone: +91XXXXXXXXXX
Available: [Your availability]

Note: The system requires AWS credentials and Twilio account for full 
functionality. A live demonstration can be arranged upon request.
```

---

## 🎯 Quick Commands Reference

**Start local server:**
```bash
cd demo-page
node server.js
```
Visit: http://localhost:8080

**Deploy to Netlify:**
- Drag `demo-page` folder to https://app.netlify.com/drop

**Deploy to Vercel:**
```bash
cd demo-page
vercel
```

**Stop local server:**
Press `Ctrl+C` in the terminal

---

## 🆘 Troubleshooting

**Port 8080 already in use:**
```bash
# Change PORT in server.js to 8081 or 8082
```

**Demo page not loading:**
- Check if server is running
- Try http://127.0.0.1:8080 instead

**Video not showing:**
- Make sure video is set to "Public" or "Unlisted"
- Use embed URL, not watch URL
- YouTube embed: `https://www.youtube.com/embed/VIDEO_ID`

---

## 🎉 You're Ready!

Your demo page is live at: **http://localhost:8080**

Next steps:
1. ✅ Test the page locally
2. 🚀 Deploy to Netlify (drag and drop)
3. 📹 Record demo video
4. 🎬 Add video to page
5. 📤 Submit with your URL

**Good luck with your submission!** 🚀
