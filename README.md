# 🚀 SocialFlow AI - Autonomous Social Media Management Platform

![SocialFlow AI Platform](https://img.shields.io/badge/Status-Active-brightgreen) ![HTML5](https://img.shields.io/badge/Frontend-HTML5%20%7C%20CSS3%20%7C%20JavaScript-orange) ![Python](https://img.shields.io/badge/Backend-Python%20Flask-blue) ![License](https://img.shields.io/badge/License-MIT-purple)

**SocialFlow AI** is a comprehensive, AI-powered social media management dashboard designed for content creators, agency managers, and marketing teams. It automates content creation, caption generation, post scheduling, trend analysis, and ROI calculation in a sleek, glassmorphic UI.

🌐 **LIVE WEBSITE DEMO:** [https://ishitasheraji.github.io/ai-automation/dashboard.html](https://ishitasheraji.github.io/ai-automation/dashboard.html)

---

## 🏗️ Architecture & System Workflow Diagram

```mermaid
graph TD
    %% User & Platform Interface
    User(["👤 User / Content Creator"]) --> |Interacts with| Dashboard["🎛️ SocialFlow Dashboard (HTML/CSS/JS)"]

    subgraph "🎨 AI Content Generation Suite"
        Dashboard --> VideoGen["📹 Video Studio (videogen.html)"]
        Dashboard --> Carousel["🎠 Carousel Designer (carousel.html)"]
        Dashboard --> Caption["✍️ Caption & Hashtag Engine (caption.html)"]
        Dashboard --> AdGen["📢 Ad Copy Generator (adgenerator.html)"]
        Dashboard --> Repurpose["🔄 Multi-Format Repurposer (repurpose.html)"]
    end

    subgraph "⚙️ AI Processing & Backend Core"
        VideoGen --> AI_Engine["🧠 AI Automation Core (script.js / Python Flask)"]
        Carousel --> AI_Engine
        Caption --> AI_Engine
        AdGen --> AI_Engine
        Repurpose --> AI_Engine
        
        AI_Engine <--> BrandVoice["🗣️ Brand Voice Memory (brandvoice.html)"]
    end

    subgraph "📊 Analytics & Optimization Engine"
        AI_Engine --> Predictor["📈 Virality Score Predictor (predictor.html)"]
        AI_Engine --> TrendRadar["📡 Sound & Topic Trend Radar (radar.html)"]
        AI_Engine --> ROICalc["💰 ROI & Revenue Calculator (roicalculator.html)"]
    end

    subgraph "🚀 Distribution & Publishing"
        Dashboard --> Schedule["📅 Visual Scheduler (schedule.html)"]
        Dashboard --> Inbox["📥 Unified Inbox (inbox.html)"]
        
        Schedule --> Socials["🌐 Social Networks (Instagram, TikTok, YouTube, X, LinkedIn)"]
        Inbox <--> Socials
    end
```

---

## ✨ Key Features

### 🎨 Content Generation & Creation Studio
- **Video Generator (`videogen.html`):** AI prompt-to-video studio for TikTok, Shorts, and Reels.
- **Carousel Studio (`carousel.html`):** Multi-slide interactive carousel designer with visual templates.
- **Caption & Hashtag Engine (`caption.html`, `hashtag.html`):** Tone-adjusted caption writer & intelligent hashtag finder.
- **Ad Copy Generator (`adgenerator.html`):** High-converting paid campaign generator for Meta & Google ads.
- **Multi-Format Repurposer (`repurpose.html`):** Turn YouTube videos or blog posts into tweets, threads, and LinkedIn posts.

### 📊 Analytics & ROI Insights
- **Performance Analytics (`analytics.html`):** Real-time engagement breakdown, follower growth, and reach analytics.
- **Viral Predictor (`predictor.html`):** AI scoring system estimating post virality prior to publishing.
- **ROI Calculator (`roicalculator.html`):** Monetization dashboard calculating revenue generated per campaign.
- **Trend Radar (`radar.html`):** Live sound, topic, and hashtag trend tracker for viral content hooks.

### 📅 Management & Workflow Automation
- **Visual Schedule Planner (`schedule.html`):** Drag-and-drop posting calendar with optimal publishing time indicators.
- **Unified Social Inbox (`inbox.html`):** Centralized DM and comment management across Instagram, YouTube, and LinkedIn.
- **Brand Voice Engine (`brandvoice.html`):** Customizable AI memory tuned to match your brand's unique tone and guidelines.
- **Automated Workflows (`workflow.html`):** Multi-step triggers (e.g., auto-reply to DMs when a post gets 100+ comments).

---

## 🌟 Live Demo Links

Click any of the links below to test the live web app directly:

| Page | Live Demo Link |
| :--- | :--- |
| 🎛️ **Main Executive Dashboard** | [Open Dashboard](https://ishitasheraji.github.io/ai-automation/dashboard.html) |
| 🔑 **Authentication & Login** | [Open Login Page](https://ishitasheraji.github.io/ai-automation/login.html) |
| 📹 **AI Video Generator** | [Open Video Studio](https://ishitasheraji.github.io/ai-automation/videogen.html) |
| 📊 **Performance Analytics** | [Open Analytics Hub](https://ishitasheraji.github.io/ai-automation/analytics.html) |
| 📅 **Content Schedule Planner** | [Open Schedule Calendar](https://ishitasheraji.github.io/ai-automation/schedule.html) |
| 🎠 **Carousel Post Designer** | [Open Carousel Creator](https://ishitasheraji.github.io/ai-automation/carousel.html) |
| 💰 **ROI Calculator** | [Open ROI Calculator](https://ishitasheraji.github.io/ai-automation/roicalculator.html) |

---

## 📁 Project Structure

```text
ai-automation/
├── assets/             # Brand logos, avatars, badges, and icons
├── backend/            # Python Flask backend services & API routes
│   └── app.py
├── tools/              # Helper utilities & background workers
├── dashboard.html      # Main Executive Overview & Command Center
├── analytics.html      # Comprehensive Analytics Dashboard
├── schedule.html       # Visual Content Planner & Calendar
├── studio.html         # Creative AI Studio Hub
├── videogen.html       # AI Video Generation Suite
├── carousel.html       # Visual Carousel Post Designer
├── inbox.html          # Unified Community & DM Inbox
├── brandvoice.html     # Brand Persona & Guidelines Configurator
├── roicalculator.html  # Campaign Return on Investment Calculator
├── dashboard.css       # Main Glassmorphism Design System Styles
├── style.css           # Utility Styles & Responsive Grid Layouts
├── script.js           # Interactive UI Controller & Simulated AI Engine
├── requirements.txt    # Python Backend Dependencies
├── Procfile            # Deployment Config for Heroku / Cloud host
└── README.md           # Project Documentation
```

---

## 🛠️ Quick Start & Local Setup

### Running the Frontend locally:
Simply open `dashboard.html` or `login.html` in any modern web browser! No local server setup needed for the frontend.

```bash
# Clone the repository
git clone https://github.com/ishitasheraji/ai-automation.git

# Navigate into the project folder
cd ai-automation

# Open in browser (on Windows)
start dashboard.html
```

### Running the Backend locally (Optional):
```bash
# Install dependencies
pip install -r requirements.txt

# Start Flask server
python backend/app.py
```

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [Issues page](https://github.com/ishitasheraji/ai-automation/issues).

---

## 📝 License

Distributed under the MIT License. See `LICENSE` for more information.

---

<p align="center">Made with ❤️ by <a href="https://github.com/ishitasheraji">Ishita Sheraji</a></p>
