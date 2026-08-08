WhatsApp Clone ��� Technical Documentation
WhatsApp Clone — Technical Documentation
1. Overview
2. High-Level Architecture
3. Tech Stack
4. Database Schema (PostgreSQL)
5. PostgreSQL Setup
6. Real-Time Messaging Design
7. API Surface — GraphQL Schema (core operations) + Auth REST
8. Feature Tickets (Backlog)
9. Suggested Build Order
10. Things You Still Need to Decide
WhatsApp Clone — Technical Documentation
Project: Real-time Chat Application (WhatsApp-style) Version: 1.0 Audience: Backend/Full-stack Developers
1. Overview
This document defines the architecture, tech stack, database design, and feature backlog for building a WhatsApp-style
messaging application. It covers:
1-on-1 and group messaging
Real-time delivery via WebSockets
Media sharing (images, video, audio, documents)
Presence (online/last seen), typing indicators
Message status (sent/delivered/read)
Push notifications
Authentication (phone-number based, like WhatsApp)
API style: This app uses GraphQL (via FastAPI + Strawberry) instead of a traditional REST API for all client-facing
CRUD/query operations. WebSockets remain the transport for real-time events (new messages, typing, presence, receipts)
— GraphQL Subscriptions wrap that same WebSocket channel so clients have a single consistent API paradigm for queries,
mutations, and live updates.
Stretch/advanced items (voice/video calling, full E2E encryption via Signal Protocol) are called out separately since they
require significantly more infrastructure (WebRTC/TURN servers, key management) and are usually phase 2+.
2. High-Level Architecture
┌─────────────────────┐
│ Clients │
│ (Mobile / Web / PWA) │
└──────────┬───────────┘
│ HTTPS (GraphQL) + WSS (GraphQL Subscriptions)
┌──────────▼───────────┐
│ API Gateway / LB │ (Nginx / Traefik)
└──────────┬───────────┘
┌──────────────┼───────────────┐
▼ ▼ ▼
┌──────────────┐ ┌──────────────┐ ┌───────────────┐
│ FastAPI │ │ FastAPI │ │ WebSocket │
│ GraphQL │ │ Auth Service │ │ Gateway │
│ (Strawberry) │ │ (REST, small)│ │ (Subscriptions)│
└───────┬──────┘ └──────┬───────┘ └───────┬────────┘
│ │ │
┌───────────┼───────────────┼──────────────────┼───────────┐
▼ ▼ ▼ ▼ ▼
┌───────────┐ ┌─────────┐ ┌─────────────┐ ┌──────────────┐ ┌─────────┐
│PostgreSQL │ │ Redis │ │ Object Store │ │ Celery / │ │ Push │
│(messages, │ │(sessions,│ │ (S3/MinIO) │ │ RQ Workers │ │ Notif. │
│ users, │ │ presence,│ │ media files │ │ (async jobs) │ │(FCM/APNs)│
│ groups) │ │ pub/sub) │ │ │ │ │ │ │
└───────────┘ └─────────┘ └─────────────┘ └──────────────┘ └─────────┘
Why this shape: - FastAPI + Strawberry (GraphQL) handles all client data operations — contacts, group
management, message history, profile — as GraphQL queries/mutations instead of many separate REST endpoints. Clients
ask for exactly the fields they need (e.g. a chat list screen can fetch conversation + last message + unread count in one
round trip). - Auth stays as a small plain REST/HTTP surface ( /auth/request-otp , /auth/verify-otp , token refresh) —
auth flows are simple request/response and don’t benefit from GraphQL’s flexible querying, so keeping them as
lightweight REST endpoints is simpler than modeling OTP flows as mutations. - A WebSocket gateway (can be the same
FastAPI app, or split out for scaling) carries GraphQL Subscriptions for real-time delivery, typing indicators, and
presence — so live updates use the same schema/types as queries and mutations. - Redis is essential — it holds
ephemeral state (who’s online, typing status) and acts as a pub/sub bus so that if a user is connected to WebSocket
server #2 but the sender is connected to server #1, messages can be routed correctly across instances. - PostgreSQL is
the source of truth for everything durable: users, messages, groups, media metadata. - Object storage (S3 or selfhosted MinIO) holds actual media files — never store binary blobs in Postgres. - Celery/RQ workers handle background
jobs: push notification dispatch, media thumbnail generation, message fan-out to large groups.
3. Tech Stack
Layer Choice Notes
Language Python 3.12+
Web Framework FastAPI
async-native, mounts the GraphQL app
+ auth routes + WebSocket gateway
API Style
GraphQL via Strawberry (strawberrygraphql)
schema-first, type-safe, integrates
natively with FastAPI + async resolvers
ASGI Server Uvicorn (behind Gunicorn in prod)
gunicorn -k
uvicorn.workers.UvicornWorker
Database PostgreSQL 16
relational integrity for
users/messages/groups
ORM
SQLAlchemy 2.0 (async) + Alembic
for migrations
resolvers call into SQLAlchemy async
sessions
Cache / Pub-Sub / Presence Redis 7 also used for rate limiting
Real-time transport
GraphQL Subscriptions over
WebSocket (Strawberry’s native
subscription support)
replaces plain ad-hoc WebSocket
messages with typed subscription
events
Message queue / background jobs
Celery with Redis or RabbitMQ as
broker
thumbnailing, push dispatch, fan-out
Object storage AWS S3 or MinIO (self-hosted, S3-
compatible)
media files
Push notifications
Firebase Cloud Messaging (FCM)
(Android/Web) + APNs (iOS)
Auth
Phone number + OTP (via Twilio/SMS
gateway) + JWT (access + refresh
tokens)
Search
Postgres full-text search initially;
Elasticsearch/Meilisearch if scale
demands
Containerization
Docker + docker-compose (dev),
Kubernetes (prod)
CI/CD GitHub Actions
Monitoring
Prometheus + Grafana, Sentry for error
tracking
4. Database Schema (PostgreSQL)
Core tables — this is the backbone. Use UUIDs for primary keys (avoids leaking sequential info, works well in distributed
systems).
-- USERS
CREATE TABLE users (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
phone_number VARCHAR(20) UNIQUE NOT NULL,
display_name VARCHAR(100) NOT NULL,
about TEXT DEFAULT 'Hey there! I am using WhatsApp Clone.',
avatar_url TEXT,
last_seen TIMESTAMPTZ,
is_online BOOLEAN DEFAULT FALSE,
created_at TIMESTAMPTZ DEFAULT now(),
updated_at TIMESTAMPTZ DEFAULT now()
);
-- CONTACTS (who has whom saved — mirrors phone contact sync)
CREATE TABLE contacts (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
owner_id UUID REFERENCES users(id) ON DELETE CASCADE,
contact_user_id UUID REFERENCES users(id) ON DELETE CASCADE,
nickname VARCHAR(100),
created_at TIMESTAMPTZ DEFAULT now(),
UNIQUE(owner_id, contact_user_id)
);
-- CONVERSATIONS (covers both 1-on-1 and group; group-specific fields nullable for 1-on-1)
CREATE TABLE conversations (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
type VARCHAR(10) NOT NULL CHECK (type IN ('direct', 'group')),
group_name VARCHAR(100),
group_avatar_url TEXT,
group_description TEXT,
disappearing_timer INT, -- in seconds, NULL if disabled
created_by UUID REFERENCES users(id),
created_at TIMESTAMPTZ DEFAULT now(),
updated_at TIMESTAMPTZ DEFAULT now()
);
-- CONVERSATION PARTICIPANTS
CREATE TABLE conversation_participants (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
user_id UUID REFERENCES users(id) ON DELETE CASCADE,
role VARCHAR(10) DEFAULT 'member' CHECK (role IN ('admin', 'member')),
joined_at TIMESTAMPTZ DEFAULT now(),
is_muted BOOLEAN DEFAULT FALSE,
last_read_message_id UUID,
UNIQUE(conversation_id, user_id)
);
Design notes: - conversations unifies direct + group chats so message/query logic doesn’t fork into two code paths. -
message_status is per-recipient so group chats can show “read by 4/6” style receipts. - Consider partitioning messages
by month once volume grows — Postgres native table partitioning keeps old data queryable but out of the hot index
path. - Media is never stored in Postgres — only the object storage URL/key.
-- MESSAGES
CREATE TABLE messages (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
sender_id UUID REFERENCES users(id),
content_type VARCHAR(20) NOT NULL CHECK (content_type IN
('text','image','video','audio','document','location','contact')),
body TEXT, -- text content, or caption for media
media_url TEXT, -- S3/MinIO object URL
media_thumbnail_url TEXT,
reply_to_message_id UUID REFERENCES messages(id),
is_view_once BOOLEAN DEFAULT FALSE, -- for view-once media
expires_at TIMESTAMPTZ, -- for disappearing messages
is_deleted BOOLEAN DEFAULT FALSE,
is_edited BOOLEAN DEFAULT FALSE,
created_at TIMESTAMPTZ DEFAULT now(),
updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_messages_conversation_created ON messages(conversation_id, created_at DESC);
-- MESSAGE STATUS (per-recipient delivery/read tracking)
CREATE TABLE message_status (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
message_id UUID REFERENCES messages(id) ON DELETE CASCADE,
user_id UUID REFERENCES users(id) ON DELETE CASCADE,
status VARCHAR(10) NOT NULL CHECK (status IN ('sent','delivered','read')),
updated_at TIMESTAMPTZ DEFAULT now(),
UNIQUE(message_id, user_id)
);
-- MESSAGE REACTIONS (emoji reactions)
CREATE TABLE message_reactions (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
message_id UUID REFERENCES messages(id) ON DELETE CASCADE,
user_id UUID REFERENCES users(id) ON DELETE CASCADE,
emoji VARCHAR(10) NOT NULL,
created_at TIMESTAMPTZ DEFAULT now(),
UNIQUE(message_id, user_id)
);

-- STARRED MESSAGES
CREATE TABLE starred_messages (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
message_id UUID REFERENCES messages(id) ON DELETE CASCADE,
user_id UUID REFERENCES users(id) ON DELETE CASCADE,
created_at TIMESTAMPTZ DEFAULT now(),
UNIQUE(message_id, user_id)
);
-- DEVICES (for push notifications, multi-device support)
CREATE TABLE devices (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
user_id UUID REFERENCES users(id) ON DELETE CASCADE,
push_token TEXT NOT NULL,
platform VARCHAR(10) CHECK (platform IN ('ios','android','web')),
created_at TIMESTAMPTZ DEFAULT now()
);
-- BLOCKED USERS
CREATE TABLE blocked_users (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
blocker_id UUID REFERENCES users(id) ON DELETE CASCADE,
blocked_id UUID REFERENCES users(id) ON DELETE CASCADE,
created_at TIMESTAMPTZ DEFAULT now(),
UNIQUE(blocker_id, blocked_id)
);
-- STATUS UPDATES ("stories" — 24hr disappearing updates)
CREATE TABLE status_updates (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
user_id UUID REFERENCES users(id) ON DELETE CASCADE,
content_type VARCHAR(10) CHECK (content_type IN ('text','image','video')),
content_url TEXT,
caption TEXT,
created_at TIMESTAMPTZ DEFAULT now(),
expires_at TIMESTAMPTZ DEFAULT (now() + interval '24 hours')
);
CREATE TABLE status_views (
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
status_id UUID REFERENCES status_updates(id) ON DELETE CASCADE,
viewer_id UUID REFERENCES users(id) ON DELETE CASCADE,
viewed_at TIMESTAMPTZ DEFAULT now(),
UNIQUE(status_id, viewer_id)
);
5. PostgreSQL Setup
5.1 Install (Ubuntu/Debian)
5.2 Create DB + user
5.3 Docker Compose (recommended for local dev)
5.4 FastAPI connection (SQLAlchemy async)
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl enable postgresql --now
sudo -u postgres psql
CREATE DATABASE whatsapp_clone;
CREATE USER whatsapp_admin WITH PASSWORD 'change_this_password';
GRANT ALL PRIVILEGES ON DATABASE whatsapp_clone TO whatsapp_admin;
ALTER DATABASE whatsapp_clone OWNER TO whatsapp_admin;
\c whatsapp_clone
CREATE EXTENSION IF NOT EXISTS "pgcrypto"; -- needed for gen_random_uuid()
version: "3.9"
services:
postgres:
image: postgres:16
environment:
POSTGRES_DB: whatsapp_clone
POSTGRES_USER: whatsapp_admin
POSTGRES_PASSWORD: change_this_password
ports:
- "5432:5432"
volumes:
- pgdata:/var/lib/postgresql/data
redis:
image: redis:7
ports:
- "6379:6379"
minio:
image: minio/minio
command: server /data --console-address ":9001"
environment:
MINIO_ROOT_USER: minioadmin
MINIO_ROOT_PASSWORD: minioadmin
ports:
- "9000:9000"
- "9001:9001"
volumes:
- miniodata:/data
volumes:
pgdata:
miniodata:
5.5 Migrations
5.6 Production tuning notes
Enable connection pooling via PgBouncer in front of Postgres once you have multiple app instances.
Set shared_buffers ~25% of RAM, effective_cache_size ~50–75% of RAM (tune with pgtune ).
Turn on WAL archiving + point-in-time recovery for backups.
Add read replicas once read traffic (chat history scrollback) becomes heavy.
6. Real-Time Messaging Design
Client opens a GraphQL Subscription over WebSocket: wss://api.example.com/graphql?token=<jwt> (Strawberry serves
subscriptions on the same endpoint as queries/mutations).
On connect, server registers user_id → connection in an in-memory map and publishes presence to Redis ( SET
presence:{user_id} online EX 60 , refreshed via heartbeat).
When a message is sent (via the sendMessage GraphQL mutation):
1. Persist message to Postgres ( status = sent ).
2. Publish the message payload to a Redis channel per conversation ( conv:{conversation_id} ).
3. Every server instance subscribes to relevant channels and pushes to any locally-connected clients subscribed to
messageAdded(conversationId: ...) .
4. If a recipient is offline, queue a push notification job (Celery) instead.
Typing indicators ( typingIndicator subscription) and read receipts ( messageStatusChanged subscription) follow the
same pub/sub pattern but are not persisted to Postgres (ephemeral, Redis-only, short TTL).
This pub/sub-over-Redis pattern is what lets you horizontally scale the subscription servers — critical, since a single server
can only hold so many open connections.
6.1 Minimal Strawberry setup (FastAPI + GraphQL + Subscriptions)
# app/db.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
DATABASE_URL = "postgresql+asyncpg://whatsapp_admin:change_this_password@localhost:5432/whatsapp_clone"
engine = create_async_engine(DATABASE_URL, echo=False, pool_size=20, max_overflow=10)
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
async def get_db():
async with async_session() as session:
yield session
pip install alembic
alembic init migrations
# edit migrations/env.py to point at your async engine + models metadata
alembic revision --autogenerate -m "init schema"
alembic upgrade head
7. API Surface — GraphQL Schema (core operations) + Auth REST
7.1 Auth endpoints (kept as plain REST — see section 6 note)
Method Endpoint Purpose
POST /auth/request-otp send OTP to phone number
POST /auth/verify-otp verify OTP, return JWT pair
POST /auth/refresh refresh access token
7.2 GraphQL Queries
Query Purpose
me current user profile
contacts list synced contacts
conversations list conversations w/ last message preview + unread count
conversation(id) single conversation detail
messages(conversationId, cursor, limit) paginated message history (cursor-based)
# app/schema.py
import strawberry
from typing import AsyncGenerator
@strawberry.type
class Message:
id: strawberry.ID
conversation_id: strawberry.ID
sender_id: strawberry.ID
body: str
created_at: str
@strawberry.type
class Query:
@strawberry.field
async def conversations(self, info) -> list[str]:
# call into SQLAlchemy async session via info.context["db"]
...
@strawberry.type
class Mutation:
@strawberry.mutation
async def send_message(self, info, conversation_id: strawberry.ID, body: str) -> Message:
# persist to Postgres, then publish to Redis channel conv:{conversation_id}
...
@strawberry.type
class Subscription:
@strawberry.subscription
async def message_added(self, info, conversation_id: strawberry.ID) -> AsyncGenerator[Message, None]:
# subscribe to Redis pub/sub channel conv:{conversation_id}, yield Message objects as they arrive
...
schema = strawberry.Schema(query=Query, mutation=Mutation, subscription=Subscription)
# app/main.py
from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter
from app.schema import schema
app = FastAPI()
graphql_app = GraphQLRouter(schema, subscription_protocols=["graphql-transport-ws", "graphql-ws"])
app.include_router(graphql_app, prefix="/graphql")
# Auth stays as plain REST — see section 7
statusFeed contacts’ active statuses
7.3 GraphQL Mutations
Mutation Purpose
updateProfile(name, avatarUrl, about) update own profile
syncContacts(hashedNumbers: [String!]!) bulk upload phone contacts, match against users
createConversation(type, participantIds, groupName) create direct or group conversation
sendMessage(conversationId, contentType, body,
mediaUrl)
send a message
editMessage(id, body) edit message
deleteMessage(id) soft delete message
reactToMessage(messageId, emoji) react with emoji
markAsRead(conversationId, messageId) update read receipt
starMessage(messageId) / unstarMessage(messageId) star or unstar a message
setDisappearingTimer(conversationId, timer) set disappearing messages timer
requestMediaUploadUrl(fileType) get pre-signed S3/MinIO upload URL
postStatus(contentType, contentUrl, caption) post a status/story
7.4 GraphQL Subscriptions (over WebSocket)
Subscription Purpose
messageAdded(conversationId) new message pushed in real time
messageStatusChanged(conversationId) delivery/read receipt updates
typingIndicator(conversationId) someone is typing
presenceChanged(userId) contact came online/offline
7.5 Example query
Use cursor-based pagination ( cursor / limit args, not offset) on the messages query — offset pagination degrades
badly on large chat histories.
8. Feature Tickets (Backlog)
Organized like Jira epics → tickets, ready to paste into your tracker.
EPIC 1: Authentication & Onboarding
T1.1 Phone number input + OTP send (SMS gateway integration, e.g. Twilio)
T1.2 OTP verification + JWT issuance (access + refresh tokens)
T1.3 Profile setup (name, avatar upload, about text)
T1.4 Contact sync (upload hashed phone numbers, match existing users)
T1.5 Multi-device session management (device table, revoke device)
query ChatListScreen {
conversations {
id
groupName
lastMessage { body createdAt senderId }
unreadCount
participants { id displayName avatarUrl isOnline }
}
}
EPIC 2: Core Messaging
T2.1 sendMessage mutation + messageAdded subscription for real-time delivery
T2.2 GraphQL schema setup (Strawberry) wired to FastAPI + SQLAlchemy async resolvers
T2.3 Delivery status (sent → delivered → read) via markAsRead mutation + messageStatusChanged subscription, perrecipient tracking
T2.4 Typing indicators ( typingIndicator subscription, ephemeral, Redis pub/sub)
T2.5 Message replies (quote a previous message)
T2.6 Edit / delete message mutations (with “This message was deleted” placeholder)
T2.7 reactToMessage mutation for emoji reactions
T2.8 Cursor-based messages query pagination + infinite scroll
T2.9 Full-text message search query (Postgres tsvector , upgrade path to Elasticsearch)
T2.10 Star / unstar messages (mutation + query + starred_messages table)
T2.11 View Once Media (flag on messages, delete immediately after view)
EPIC 3: Media Sharing
T3.1 Pre-signed upload URL generation (S3/MinIO)
T3.2 Image messages + thumbnail generation (Celery worker + Pillow)
T3.3 Video messages + thumbnail extraction (ffmpeg worker)
T3.4 Voice notes (audio recording/upload/playback)
T3.5 Document/file sharing with type icons
T3.6 Location sharing (lat/lng message type)
T3.7 Contact card sharing
EPIC 4: Group Chats
T4.1 Create group, add/remove members
T4.2 Group roles (admin/member) + permission checks
T4.3 Group info edit (name, avatar, description)
T4.4 Group read receipts (“read by X of Y”)
T4.5 Leave group / remove member / delete group
T4.6 Group invite links
EPIC 5: Presence & Status
T5.1 Online/offline presence via Redis + heartbeat
T5.2 “Last seen” timestamp with privacy setting (everyone/contacts/nobody)
T5.3 Status updates (“stories”) — post, 24hr expiry cron job
T5.4 Status view tracking (who viewed)
EPIC 6: Notifications
T6.1 Device token registration (FCM/APNs)
T6.2 Push notification dispatch worker (Celery task on offline recipient)
T6.3 Mute conversation / mute notifications
T6.4 Notification payload includes conversation deep-link
EPIC 7: Privacy & Safety
T7.1 Block/unblock user
T7.2 Report user/message
T7.3 Privacy settings (last seen, profile photo, about visibility)
T7.4 Two-step verification (PIN on top of OTP)
T7.5 Disappearing Messages (timer setting per conversation, cron job to prune expired messages)
T7.6 Chat Lock (client-side biometrics to lock specific chats)
EPIC 8: Infrastructure & Ops
T8.1 Dockerize all services + docker-compose for local dev
T8.2 Alembic migration pipeline
T8.3 CI/CD (GitHub Actions: lint, test, build, deploy)
T8.4 Structured logging + Sentry error tracking
T8.5 Prometheus metrics + Grafana dashboards
T8.6 Rate limiting (Redis-based, per-user per-endpoint)
T8.7 Horizontal scaling test for WebSocket gateway (multi-instance + Redis pub/sub)
T8.8 Database backup strategy (WAL + scheduled dumps)
STRETCH / Phase 2 (flagging complexity up front)
S1 Voice/video calling — requires WebRTC + TURN/STUN servers (e.g. coturn); significant infra beyond this doc’s
scope.
S2 End-to-end encryption (Signal Protocol) — requires client-side key generation/exchange (X3DH + Double Ratchet);
server becomes a blind relay for ciphertext only. This is a major undertaking, not a bolt-on.
S3 Message backup/export & multi-device sync of history.
S4 Broadcast lists / channels.
9. Suggested Build Order
1. Auth + user profile (Epic 1)
2. Core 1-on-1 messaging over GraphQL mutations + subscriptions (Epic 2, minus search/reactions)
3. Media upload pipeline (Epic 3)
4. Group chat (Epic 4)
5. Presence + status (Epic 5)
6. Push notifications (Epic 6)
7. Privacy/safety + infra hardening (Epic 7, 8)
8. Only then consider calling/E2EE (Phase 2)
10. Things You Still Need to Decide
SMS provider for OTP (Twilio, MSG91, AWS SNS) — cost and country coverage differ a lot.
Self-host vs managed Postgres (RDS/Cloud SQL vs your own server) — managed is far less ops burden.
Object storage: AWS S3 (simplest, pay-as-you-go) vs MinIO (self-hosted, more control/lower cost at scale).
Mobile client stack (this doc is backend-only) — React Native, Flutter, or native iOS/Android.
Deployment target: single VPS with docker-compose (fine for MVP) vs Kubernetes (needed once you scale past one
box).
End of document.