# Invoice Management System with Real-Time Chat

A full-stack Invoice Management System built with Django that enables businesses to manage invoices, products, clients, and user accounts while providing a built-in real-time chat system for seamless communication.

## Features

### Authentication
- User Registration
- User Login & Logout
- JWT Authentication
- User Profile Management

### Invoice Management
- Create Invoice
- Update Invoice
- Delete Invoice
- View Invoice History

### Product Management
- Add Products
- Update Products
- Delete Products
- Product Listing

### Client Management
- Add Clients
- Update Client Information
- Delete Clients
- Client Directory

### Real-Time Chat
- One-to-One Messaging
- Group Chat
- Online/Offline User Presence
- Real-Time Notifications
- WebSocket Communication
- Firebase Push Notifications

### Background Processing
- Celery Task Queue
- Redis Message Broker

---

## Tech Stack

### Backend
- Python
- Django
- Django REST Framework
- Django Channels

### Database
- PostgreSQL

### Real-Time Communication
- WebSockets
- Redis

### Authentication
- JWT Authentication

### Notifications
- Firebase Cloud Messaging (FCM)

### Background Tasks
- Celery

---

## Project Structure

```
Invoice Management
│
├── Accounts
├── Clients
├── Products
├── Invoice
├── Chat
├── Notifications
└── User Management
```

---

### Create Virtual Environment

```bash
python -m venv env
```

Windows

```bash
env\Scripts\activate
```

Linux/macOS

```bash
source env/bin/activate
```

---

### Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Configure Environment Variables

Create a `.env` file in the project root.

Example:

```env
SECRET_KEY=your_secret_key

DB_NAME=your_database
DB_USER=your_user
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432

CELERY_BROKER_URL=your_url

FIREBASE_CREDENTIALS=firebase-service-account.json
```

---

### Apply Migrations

```bash
python manage.py migrate
```

---

### Run Development Server

```bash
python manage.py runserver
```

---

## Technologies Used

- Python
- Django
- Django REST Framework
- Django Channels
- PostgreSQL
- Redis
- Celery
- WebSockets
- Firebase Cloud Messaging

---

## Future Enhancements

- Voice Calling
- Video Calling
- File Sharing
- Invoice PDF Export
- Dashboard Analytics
- Email Notifications
- Payment Integration

---

## Author

**Mohamed Sameer**

GitHub: https://github.com/sameee07
