# AI-Setu Demo Script - Hindi ↔ English Translation

## Setup (Before Demo)

1. **Start Server**:
   ```bash
   cd twilio-integration
   node server.js
   ```

2. **Initiate Calls**:
   - Open browser: `http://localhost:3000/start`
   - Both phones will ring
   - Answer both calls

3. **Wait for Welcome Messages**:
   - Caller A hears: "Welcome to AI Setu. You are Caller A. Please speak in Hindi."
   - Caller B hears: "Welcome to AI Setu. You are Caller B. Please speak in English."

---

## Demo Script - Farmer & Buyer Negotiation

### Scenario
- **Caller A (Hindi)**: Farmer selling wheat
- **Caller B (English)**: Buyer wanting to purchase wheat

---

## ROUND 1: Introduction (0:00 - 0:30)

### 👤 Caller A Speaks FIRST (Hindi) - 6 seconds
**Hindi**: "नमस्ते, मैं एक किसान हूं और मेरे पास गेहूं बेचने के लिए है"

**Pronunciation**: "Namaste, main ek kisaan hoon aur mere paas gehun bechne ke liye hai"

**English Translation**: "Hello, I am a farmer and I have wheat to sell"

**⏱️ TIMING**: 
- Speak for 6 seconds
- Wait 10 seconds for translation to play to Caller B
- Total: 16 seconds

---

### 👤 Caller B Responds (English) - 5 seconds
**English**: "Hello, I am interested in buying wheat. What is your price per kilogram?"

**⏱️ TIMING**:
- Speak for 5 seconds
- Wait 10 seconds for translation to play to Caller A
- Total: 15 seconds

---

## ROUND 2: Price Discussion (0:30 - 1:00)

### 👤 Caller A (Hindi) - 7 seconds
**Hindi**: "मेरी कीमत तीस रुपये प्रति किलोग्राम है और गेहूं की गुणवत्ता बहुत अच्छी है"

**Pronunciation**: "Meri keemat tees rupaye prati kilogram hai aur gehun ki gunavatta bahut acchi hai"

**English Translation**: "My price is thirty rupees per kilogram and the wheat quality is very good"

**⏱️ TIMING**: 
- Speak for 7 seconds
- Wait 10 seconds
- Total: 17 seconds

---

### 👤 Caller B (English) - 6 seconds
**English**: "That price is too high. Can you reduce it to twenty five rupees per kilogram?"

**⏱️ TIMING**:
- Speak for 6 seconds
- Wait 10 seconds
- Total: 16 seconds

---

## ROUND 3: Negotiation (1:00 - 1:30)

### 👤 Caller A (Hindi) - 8 seconds
**Hindi**: "मैं आपको छूट दे सकता हूं। अगर आप सौ किलो से ज्यादा खरीदते हैं तो मैं अट्ठाईस रुपये प्रति किलो दे सकता हूं"

**Pronunciation**: "Main aapko chhoot de sakta hoon. Agar aap sau kilo se zyada kharidte hain to main atthais rupaye prati kilo de sakta hoon"

**English Translation**: "I can give you a discount. If you buy more than one hundred kilograms, I can give twenty eight rupees per kilogram"

**⏱️ TIMING**: 
- Speak for 8 seconds
- Wait 10 seconds
- Total: 18 seconds

---

### 👤 Caller B (English) - 5 seconds
**English**: "Okay, I agree. I will buy one hundred and fifty kilograms at twenty eight rupees"

**⏱️ TIMING**:
- Speak for 5 seconds
- Wait 10 seconds
- Total: 15 seconds

---

## ROUND 4: Agreement Confirmation (1:30 - 2:00)

### 👤 Caller A (Hindi) - 6 seconds
**Hindi**: "बहुत अच्छा। मैं सहमत हूं। कुल कीमत चार हजार दो सौ रुपये होगी"

**Pronunciation**: "Bahut accha. Main sahamat hoon. Kul keemat chaar hazaar do sau rupaye hogi"

**English Translation**: "Very good. I agree. The total price will be four thousand two hundred rupees"

**⏱️ TIMING**: 
- Speak for 6 seconds
- Wait 10 seconds
- Total: 16 seconds

---

### 👤 Caller B (English) - 5 seconds
**English**: "Perfect. I confirm the deal. When can you deliver the wheat?"

**⏱️ TIMING**:
- Speak for 5 seconds
- Wait 10 seconds
- Total: 15 seconds

---

### 👤 Caller A (Hindi) - 5 seconds
**Hindi**: "मैं कल सुबह गेहूं डिलीवर कर सकता हूं"

**Pronunciation**: "Main kal subah gehun deliver kar sakta hoon"

**English Translation**: "I can deliver the wheat tomorrow morning"

**⏱️ TIMING**: 
- Speak for 5 seconds
- Wait 10 seconds
- Total: 15 seconds

---

### 👤 Caller B (English) - 3 seconds
**English**: "Excellent. Thank you very much"

**⏱️ TIMING**:
- Speak for 3 seconds
- Wait 10 seconds
- Total: 13 seconds

---

## ROUND 5: Final Confirmation (2:00 - 2:15)

### 👤 Caller A (Hindi) - 3 seconds
**Hindi**: "धन्यवाद। नमस्ते"

**Pronunciation**: "Dhanyavaad. Namaste"

**English Translation**: "Thank you. Goodbye"

**⏱️ TIMING**: 
- Speak for 3 seconds
- Wait 5 seconds
- Total: 8 seconds

---

## After Demo

**Wait 5 seconds, then both callers can hang up**

The system will:
- ✅ Detect the agreement (Bedrock - if payment fixed)
- ✅ Generate PDF receipt (Ledger-Lock)
- ✅ Send SMS to both parties

---

## Quick Reference Card

### Caller A (Hindi Speaker) - Phone: +917207658298

| Round | What to Say (Hindi) | Duration | Wait |
|-------|---------------------|----------|------|
| 1 | नमस्ते, मैं एक किसान हूं और मेरे पास गेहूं बेचने के लिए है | 6 sec | 10 sec |
| 2 | मेरी कीमत तीस रुपये प्रति किलोग्राम है और गेहूं की गुणवत्ता बहुत अच्छी है | 7 sec | 10 sec |
| 3 | मैं आपको छूट दे सकता हूं। अगर आप सौ किलो से ज्यादा खरीदते हैं तो मैं अट्ठाईस रुपये प्रति किलो दे सकता हूं | 8 sec | 10 sec |
| 4 | बहुत अच्छा। मैं सहमत हूं। कुल कीमत चार हजार दो सौ रुपये होगी | 6 sec | 10 sec |
| 5 | मैं कल सुबह गेहूं डिलीवर कर सकता हूं | 5 sec | 10 sec |
| 6 | धन्यवाद। नमस्ते | 3 sec | 5 sec |

**Total Time**: ~2 minutes 15 seconds

---

### Caller B (English Speaker) - Phone: +917989408248

| Round | What to Say (English) | Duration | Wait |
|-------|----------------------|----------|------|
| 1 | Hello, I am interested in buying wheat. What is your price per kilogram? | 5 sec | 10 sec |
| 2 | That price is too high. Can you reduce it to twenty five rupees per kilogram? | 6 sec | 10 sec |
| 3 | Okay, I agree. I will buy one hundred and fifty kilograms at twenty eight rupees | 5 sec | 10 sec |
| 4 | Perfect. I confirm the deal. When can you deliver the wheat? | 5 sec | 10 sec |
| 5 | Excellent. Thank you very much | 3 sec | 10 sec |

**Total Time**: ~2 minutes 10 seconds

---

## Critical Rules for Smooth Demo

### ✅ DO:
1. **Speak clearly and slowly** - System needs to transcribe accurately
2. **Speak for at least 5 seconds** - Minimum buffer requirement
3. **Wait 10 seconds after speaking** - Give time for translation to play
4. **Listen for the translated audio** - Confirm it's working
5. **Speak one at a time** - Never overlap

### ❌ DON'T:
1. **Don't speak too fast** - Transcription will fail
2. **Don't speak for less than 5 seconds** - Buffer won't trigger
3. **Don't interrupt** - Wait for translation to finish
4. **Don't hang up immediately** - Wait for final audio
5. **Don't speak at the same time** - System can't handle overlap

---

## Troubleshooting During Demo

### If no translation is heard:
- **Check**: Did you speak for at least 5 seconds?
- **Check**: Did you wait 10 seconds?
- **Solution**: Repeat the sentence, speak slower and longer

### If call disconnects:
- **Reason**: Tried to play audio but call ended
- **Solution**: Restart demo, don't hang up too early

### If transcription is wrong:
- **Reason**: Background noise or unclear speech
- **Solution**: Speak more clearly, reduce background noise

---

## Expected Server Logs

You should see this pattern for each exchange:

```
🎙️  caller_A buffer: 4.0s (32000 bytes)
✅ caller_A buffer full (4.0s), processing...
🔄 Processing audio from caller_A
🎤 Transcribing audio (hi-IN)...
📝 caller_A said: [Hindi text]
🔄 Translated: [English text]
🎵 Synthesizing "[English text]" in en-IN
✅ Polly: Generated 1024 bytes of audio for en-IN
🎯 Sending en-IN audio to caller_B
✅ Audio queued to play in caller_B's call (en-IN)
✅ Translation pipeline completed: caller_A → caller_B
```

---

## Demo Success Checklist

- [ ] Server started successfully
- [ ] Both phones rang
- [ ] Both calls answered
- [ ] Caller A spoke Hindi (6 exchanges)
- [ ] Caller B heard English translations
- [ ] Caller B spoke English (5 exchanges)
- [ ] Caller A heard Hindi translations
- [ ] Agreement detected (if Bedrock working)
- [ ] Both parties hung up gracefully

---

## Alternative Short Demo (30 seconds)

If you need a quick demo:

### Caller A (Hindi):
"नमस्ते, मैं गेहूं बेचना चाहता हूं। कीमत तीस रुपये प्रति किलो है"
(Hello, I want to sell wheat. Price is thirty rupees per kilo)

**Wait 10 seconds**

### Caller B (English):
"Hello, I will buy fifty kilograms at thirty rupees per kilogram"

**Wait 10 seconds**

### Caller A (Hindi):
"ठीक है, मैं सहमत हूं"
(Okay, I agree)

**Done!**

---

## Print This Page

Print this script and keep it next to both phones during the demo for easy reference!

**Good luck with your demo! 🚀**
