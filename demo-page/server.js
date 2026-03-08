const express = require('express');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 8080;

// Serve static files
app.use(express.static(__dirname));

// Main demo page
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'index.html'));
});

// Health check
app.get('/health', (req, res) => {
    res.json({ status: 'healthy', service: 'AI-Setu Demo Page' });
});

app.listen(PORT, () => {
    console.log(`🌐 Demo page running at http://localhost:${PORT}`);
    console.log(`📊 Share this URL with evaluators`);
});
