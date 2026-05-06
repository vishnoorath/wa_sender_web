# WhatsApp Sender - Campaign Manager (Web Version)

A Django-based web application for managing and sending bulk WhatsApp messages via the MSG91 API. This version replaces the legacy desktop interface with a containerized web portal.

## Overview

This application provides a centralized web interface to manage WhatsApp campaigns. It replaces fragmented send-*.py scripts and Kivy desktop files with a robust, multi-user accessible platform that stores campaign history in a local SQLite database.

## Features

- **Dockerized Deployment**: Run the entire stack using a single Docker container with persistent volume mapping for data.
- **Web-Based CSV Upload**: Drag-and-drop recipient CSV files directly into the browser.
- **Dynamic Column Mapping**: Use a web UI to map CSV headers to Phone Number, Language, and Name fields—no code changes required.
- **Multi-language Template Engine**: Configure different MSG91 templates and Media URLs (Image/Video) for each language (GU, HI, MR, ML, EN).
- **Asynchronous Processing**: Campaigns run in the background, allowing you to monitor progress via a live dashboard without keeping the page open.
- **Audit Logs**: All success and failure responses are stored in SQLite and exportable as message_log.csv.

## Project Structure

```
wa_sender_web/
├── Dockerfile              # Container configuration
├── docker-compose.yml      # Service orchestration
├── manage.py               # Django entry point
├── requirements.txt        # Python dependencies
├── core/                   # Project settings (WSGI/ASGI)
├── campaign_manager/       # Main application logic
│   ├── models.py           # SQL Schemas (Campaign, Recipient, Template)
│   ├── tasks.py            # Background API execution logic
│   ├── views.py            # Web interface views
│   ├── services/           
│   │   ├── csv_service.py  # Pandas-based parsing and validation
│   │   └── msg91_service.py # MSG91 API client
│   └── templates/          # HTML interfaces (Upload, Map, Progress)
└── data/                   # Persistent SQLite DB storage (Volume mapped)
```

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- MSG91 API account with Auth Key

### Installation & Deployment

1. Clone the repository
2. Copy `.env.example` to `.env` and set your MSG91_AUTH_KEY
3. Build and run:

```bash
cd wa_sender_web
docker-compose up --build
```

4. Access the application at http://localhost:8000

### Development (Without Docker)

```bash
cd wa_sender_web
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Usage Workflow

1. **Setup**: Enter your MSG91 Auth Key in Settings
2. **Create Campaign**: Give your campaign a name
3. **Upload CSV**: Drag-and-drop your recipient CSV file
4. **Map Columns**: Select which CSV columns map to Phone, Language, Name
5. **Configure Templates**: Assign MSG91 template names and media URLs per language
6. **Execute**: Start the campaign and monitor progress
7. **Export**: Download message logs as CSV

## CSV File Format

### User CSV (Recipients)

| Column | Required | Description |
|--------|----------|-------------|
| PhoneNumber | Yes | 10-digit Indian mobile number |
| PreferredLanguage | No | Language code (GU, HI, MR, ML, EN) |
| SPFullName | No | Recipient name for personalization |

## MSG91 API Configuration

| Setting | Default Value |
|---------|-------------|
| Endpoint | https://control.msg91.com/api/v5/whatsapp/whatsapp-outbound-message/bulk/ |
| Integrated Number | 919326632361 |
| Content Type | template |

## License

MIT
