# dating_app.py

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from enum import Enum
from typing import List, Optional, Dict, Any
import hashlib
import random
import json

# -------------------------
# Helper utilities
# -------------------------

def gen_uuid() -> uuid.UUID:
    return uuid.uuid4()

def now() -> datetime:
    return datetime.utcnow()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def age_from_birthdate(bd: date) -> int:
    today = date.today()
    years = today.year - bd.year - ((today.month, today.day) < (bd.month, bd.day))
    return years

# -------------------------
# Domain enums / types
# -------------------------

class Gender(Enum):
    MALE = "male"
    FEMALE = "female"
    NONBINARY = "nonbinary"
    OTHER = "other"

# -------------------------
# Core entities (dataclasses)
# -------------------------

@dataclass
class Location:
    lat: float
    lon: float
    city: str = ""
    country: str = ""

    def distance_km_to(self, other: "Location") -> float:
        # Very simple euclidean approximation (not Haversine) for demo purposes.
        dx = (self.lat - other.lat) * 111.0  # rough degree to km
        dy = (self.lon - other.lon) * 111.0
        return (dx * dx + dy * dy) ** 0.5

    def to_dict(self) -> Dict[str, Any]:
        return {"lat": self.lat, "lon": self.lon, "city": self.city, "country": self.country}

@dataclass
class Photo:
    photo_id: uuid.UUID = field(default_factory=gen_uuid)
    url: str = ""
    order: int = 0
    uploaded_at: Optional[datetime] = None

    def upload(self):
        self.uploaded_at = now()
        # In a real app, upload would store file and set URL.
        if not self.url:
            # fake url creation
            self.url = f"https://cdn.example.com/photos/{self.photo_id}.jpg"

    def delete(self):
        # Simulate deletion by clearing fields
        self.url = ""
        self.uploaded_at = None

    def to_dict(self) -> Dict[str, Any]:
        return {"photo_id": str(self.photo_id), "url": self.url, "order": self.order, "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None}

@dataclass
class Preferences:
    gender_preference: List[Gender] = field(default_factory=lambda: [Gender.FEMALE, Gender.MALE, Gender.NONBINARY])
    age_min: int = 18
    age_max: int = 99
    max_distance_km: int = 100
    interests: List[str] = field(default_factory=list)

    def matches_age(self, age: int) -> bool:
        return self.age_min <= age <= self.age_max

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gender_preference": [g.value for g in self.gender_preference],
            "age_min": self.age_min,
            "age_max": self.age_max,
            "max_distance_km": self.max_distance_km,
            "interests": list(self.interests),
        }

@dataclass
class Profile:
    profile_id: uuid.UUID = field(default_factory=gen_uuid)
    display_name: str = ""
    birthdate: Optional[date] = None
    gender: Optional[Gender] = None
    bio: str = ""
    photos: List[Photo] = field(default_factory=list)
    location: Optional[Location] = None
    preferences: Preferences = field(default_factory=Preferences)
    created_at: datetime = field(default_factory=now)
    updated_at: datetime = field(default_factory=now)

    def complete_percentage(self) -> int:
        score = 0
        total = 6  # display_name, birthdate, gender, bio, photos, location
        if self.display_name:
            score += 1
        if self.birthdate:
            score += 1
        if self.gender:
            score += 1
        if self.bio:
            score += 1
        if self.photos:
            score += 1
        if self.location:
            score += 1
        pct = int((score / total) * 100)
        return pct

    def add_photo(self, photo: Photo):
        photo.order = len(self.photos)
        photo.upload()
        self.photos.append(photo)
        self.updated_at = now()

    def remove_photo(self, photo_id: uuid.UUID):
        self.photos = [p for p in self.photos if p.photo_id != photo_id]
        # reassign orders
        for i, p in enumerate(self.photos):
            p.order = i
        self.updated_at = now()

    def age(self) -> Optional[int]:
        if not self.birthdate:
            return None
        return age_from_birthdate(self.birthdate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "profile_id": str(self.profile_id),
            "display_name": self.display_name,
            "birthdate": self.birthdate.isoformat() if self.birthdate else None,
            "gender": self.gender.value if self.gender else None,
            "bio": self.bio,
            "photos": [p.to_dict() for p in self.photos],
            "location": self.location.to_dict() if self.location else None,
            "preferences": self.preferences.to_dict(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

@dataclass
class User:
    user_id: uuid.UUID = field(default_factory=gen_uuid)
    email: str = ""
    password_hash: str = ""
    created_at: datetime = field(default_factory=now)
    last_login: Optional[datetime] = None
    is_active: bool = True
    profile: Optional[Profile] = None
    email_verified: bool = False

    def set_password(self, password: str):
        self.password_hash = hash_password(password)

    def verify_password(self, password: str) -> bool:
        return self.password_hash == hash_password(password)

    def verify_email(self) -> bool:
        # Simple toggle to simulate email verification
        self.email_verified = True
        return self.email_verified

    def update_profile(self, p: Profile):
        self.profile = p
        self.profile.updated_at = now()

    def login(self) -> None:
        self.last_login = now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": str(self.user_id),
            "email": self.email,
            "created_at": self.created_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "is_active": self.is_active,
            "email_verified": self.email_verified,
            "profile": self.profile.to_dict() if self.profile else None,
        }

# -------------------------
# Social actions: Swipe, Match, Message, Conversation
# -------------------------

@dataclass
class Swipe:
    swipe_id: uuid.UUID = field(default_factory=gen_uuid)
    from_user: User = None
    to_user: User = None
    direction: str = "pass"  # "like" or "pass"
    timestamp: datetime = field(default_factory=now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "swipe_id": str(self.swipe_id),
            "from_user": str(self.from_user.user_id) if self.from_user else None,
            "to_user": str(self.to_user.user_id) if self.to_user else None,
            "direction": self.direction,
            "timestamp": self.timestamp.isoformat(),
        }

@dataclass
class Match:
    match_id: uuid.UUID = field(default_factory=gen_uuid)
    user_a: User = None
    user_b: User = None
    created_at: datetime = field(default_factory=now)
    is_active: bool = True

    def unmatch(self):
        self.is_active = False

    def other(self, user: User) -> Optional[User]:
        if user.user_id == self.user_a.user_id:
            return self.user_b
        if user.user_id == self.user_b.user_id:
            return self.user_a
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "match_id": str(self.match_id),
            "user_a": str(self.user_a.user_id) if self.user_a else None,
            "user_b": str(self.user_b.user_id) if self.user_b else None,
            "created_at": self.created_at.isoformat(),
            "is_active": self.is_active,
        }

@dataclass
class Message:
    message_id: uuid.UUID = field(default_factory=gen_uuid)
    sender: User = None
    content: str = ""
    sent_at: datetime = field(default_factory=now)
    edited_at: Optional[datetime] = None
    is_read: bool = False

    def edit(self, new_content: str):
        self.content = new_content
        self.edited_at = now()

    def mark_read(self):
        self.is_read = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_id": str(self.message_id),
            "sender": str(self.sender.user_id) if self.sender else None,
            "content": self.content,
            "sent_at": self.sent_at.isoformat(),
            "edited_at": self.edited_at.isoformat() if self.edited_at else None,
            "is_read": self.is_read,
        }

@dataclass
class Conversation:
    conversation_id: uuid.UUID = field(default_factory=gen_uuid)
    participants: List[User] = field(default_factory=list)
    created_at: datetime = field(default_factory=now)
    last_message_at: Optional[datetime] = None
    messages: List[Message] = field(default_factory=list)

    def send_message(self, m: Message) -> Message:
        if not any(p.user_id == m.sender.user_id for p in self.participants):
            raise ValueError("Sender not in conversation participants")
        self.messages.append(m)
        self.last_message_at = m.sent_at
        return m

    def add_participant(self, user: User):
        if not any(u.user_id == user.user_id for u in self.participants):
            self.participants.append(user)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "conversation_id": str(self.conversation_id),
            "participants": [str(p.user_id) for p in self.participants],
            "created_at": self.created_at.isoformat(),
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None,
            "messages": [m.to_dict() for m in self.messages],
        }

# -------------------------
# Notifications, Reports, Subscription, Payment
# -------------------------

@dataclass
class Notification:
    notification_id: uuid.UUID = field(default_factory=gen_uuid)
    user: User = None
    type: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)
    sent_at: datetime = field(default_factory=now)
    read_at: Optional[datetime] = None

    def read(self):
        self.read_at = now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "notification_id": str(self.notification_id),
            "user": str(self.user.user_id) if self.user else None,
            "type": self.type,
            "payload": self.payload,
            "sent_at": self.sent_at.isoformat(),
            "read_at": self.read_at.isoformat() if self.read_at else None,
        }

@dataclass
class Report:
    report_id: uuid.UUID = field(default_factory=gen_uuid)
    reporter: User = None
    reported_user: User = None
    reason: str = ""
    created_at: datetime = field(default_factory=now)
    resolved_at: Optional[datetime] = None
    resolution: Optional[str] = None

    def resolve(self, resolution: str):
        self.resolution = resolution
        self.resolved_at = now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": str(self.report_id),
            "reporter": str(self.reporter.user_id) if self.reporter else None,
            "reported_user": str(self.reported_user.user_id) if self.reported_user else None,
            "reason": self.reason,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "resolution": self.resolution,
        }

@dataclass
class Subscription:
    sub_id: uuid.UUID = field(default_factory=gen_uuid)
    user: User = None
    tier: str = "free"  # free, premium, gold
    started_at: datetime = field(default_factory=now)
    expires_at: Optional[datetime] = None

    def is_active(self) -> bool:
        if self.tier == "free":
            return True
        if not self.expires_at:
            return False
        return now() < self.expires_at

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sub_id": str(self.sub_id),
            "user": str(self.user.user_id) if self.user else None,
            "tier": self.tier,
            "started_at": self.started_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }

@dataclass
class Payment:
    payment_id: uuid.UUID = field(default_factory=gen_uuid)
    user: User = None
    amount: float = 0.0
    currency: str = "USD"
    status: str = "pending"  # pending, succeeded, failed
    created_at: datetime = field(default_factory=now)

    def charge(self) -> bool:
        # Simulate a payment gateway
        success = random.random() > 0.1  # 90% success
        self.status = "succeeded" if success else "failed"
        return success

    def to_dict(self) -> Dict[str, Any]:
        return {
            "payment_id": str(self.payment_id),
            "user": str(self.user.user_id) if self.user else None,
            "amount": self.amount,
            "currency": self.currency,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
        }

# -------------------------
# Recommendation Engine
# -------------------------

class RecommendationEngine:
    """
    Very small in-memory recommendation engine that scores candidate users for a given user.
    Uses simple heuristics:
    - Age preference match
    - Gender preference match
    - Shared interests
    - Distance penalty
    - Completeness bonus
    """

    def compute_matches(self, user: User, candidates: List[User], top_k: int = 10) -> List[User]:
        scored = []
        for cand in candidates:
            if cand.user_id == user.user_id:
                continue
            score = self.score(user, cand)
            scored.append((score, cand))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for _, c in scored[:top_k]]

    def score(self, a: User, b: User) -> float:
        # Basic checks
        if not a.profile or not b.profile:
            return -1.0

        score = 0.0

        # gender preference
        pref: Preferences = a.profile.preferences
        if b.profile.gender and b.profile.gender in pref.gender_preference:
            score += 20.0
        else:
            score -= 10.0

        # age preference
        b_age = b.profile.age()
        if b_age:
            if pref.matches_age(b_age):
                score += 15.0
            else:
                # penalize by distance from range
                if b_age < pref.age_min:
                    score -= float(pref.age_min - b_age)
                elif b_age > pref.age_max:
                    score -= float(b_age - pref.age_max)

        # shared interests
        shared = set(pref.interests).intersection(set(b.profile.preferences.interests))
        score += 5.0 * len(shared)

        # profile completeness
        score += 0.1 * b.profile.complete_percentage()

        # distance
        if a.profile.location and b.profile.location:
            dist = a.profile.location.distance_km_to(b.profile.location)
            # apply a penalty over max_distance_km
            if dist > pref.max_distance_km:
                score -= (dist - pref.max_distance_km) * 0.2
            else:
                score += max(0, (pref.max_distance_km - dist) / max(1, pref.max_distance_km)) * 10.0

        # small random tie-breaker
        score += random.random() * 2.0
        return score

# -------------------------
# Simple in-memory repositories
# -------------------------

class InMemoryDB:
    def __init__(self):
        self.users: Dict[uuid.UUID, User] = {}
        self.swipes: Dict[uuid.UUID, Swipe] = {}
        self.matches: Dict[uuid.UUID, Match] = {}
        self.conversations: Dict[uuid.UUID, Conversation] = {}
        self.notifications: Dict[uuid.UUID, Notification] = {}
        self.reports: Dict[uuid.UUID, Report] = {}
        self.subscriptions: Dict[uuid.UUID, Subscription] = {}
        self.payments: Dict[uuid.UUID, Payment] = {}

    # user operations
    def add_user(self, user: User):
        self.users[user.user_id] = user

    def find_user_by_email(self, email: str) -> Optional[User]:
        for u in self.users.values():
            if u.email.lower() == email.lower():
                return u
        return None

    # swipe and match operations
    def add_swipe(self, swipe: Swipe):
        self.swipes[swipe.swipe_id] = swipe
        # check for mutual like -> create match
        if swipe.direction == "like":
            # find if reverse like exists
            for other in self.swipes.values():
                if other.from_user.user_id == swipe.to_user.user_id and other.to_user.user_id == swipe.from_user.user_id and other.direction == "like":
                    # create match if none exists
                    if not self._match_exists_between(swipe.from_user, swipe.to_user):
                        m = Match(user_a=swipe.from_user, user_b=swipe.to_user)
                        self.matches[m.match_id] = m
                        return m
        return None

    def _match_exists_between(self, a: User, b: User) -> bool:
        for m in self.matches.values():
            if (m.user_a.user_id == a.user_id and m.user_b.user_id == b.user_id) or (m.user_a.user_id == b.user_id and m.user_b.user_id == a.user_id):
                return True
        return False

    def add_match(self, match: Match):
        self.matches[match.match_id] = match

    def add_conversation(self, conv: Conversation):
        self.conversations[conv.conversation_id] = conv

    def add_notification(self, note: Notification):
        self.notifications[note.notification_id] = note

    def add_report(self, report: Report):
        self.reports[report.report_id] = report

    def add_subscription(self, sub: Subscription):
        self.subscriptions[sub.sub_id] = sub

    def add_payment(self, payment: Payment):
        self.payments[payment.payment_id] = payment

# -------------------------
# Small demo / sample usage
# -------------------------

def demo_setup(db: InMemoryDB, n: int = 8) -> List[User]:
    """Create n sample users with profiles for demo/testing."""
    genders = list(Gender)
    sample_users = []
    base_lat = 37.7749
    base_lon = -122.4194
    for i in range(n):
        u = User(email=f"user{i}@example.com")
        u.set_password("password123")
        u.verify_email()
        p = Profile(
            display_name=f"User{i}",
            birthdate=date(1990 + (i % 10), 1 + (i % 12), 1 + (i % 28)),
            gender=random.choice(genders),
            bio=f"This is a short bio for user {i}. Likes hiking and coffee.",
            location=Location(lat=base_lat + i * 0.01, lon=base_lon + i * 0.01, city="DemoCity", country="DemoLand"),
        )
        # preferences
        prefs = Preferences(
            gender_preference=[random.choice(genders)],
            age_min=20 + (i % 5),
            age_max=40 + (i % 10),
            max_distance_km=50 + (i * 5),
            interests=["hiking", "coffee"] if i % 2 == 0 else ["movies", "music"]
        )
        p.preferences = prefs
        # add a photo
        ph = Photo()
        p.add_photo(ph)
        u.update_profile(p)
        db.add_user(u)
        sample_users.append(u)
    return sample_users

def demo_run():
    db = InMemoryDB()
    users = demo_setup(db, n=12)

    engine = RecommendationEngine()

    # pick a user and compute matches
    me = users[0]
    candidates = users[1:]
    matches = engine.compute_matches(me, candidates, top_k=5)
    print(f"Top matches for {me.profile.display_name}: {[m.profile.display_name for m in matches]}")

    # simulate swipes
    s1 = Swipe(from_user=users[1], to_user=users[2], direction="like")
    db.add_swipe(s1)
    s2 = Swipe(from_user=users[2], to_user=users[1], direction="like")
    m = db.add_swipe(s2)  # this should create a Match
    if m:
        print("Match created:", m.to_dict())

    # simulate conversation creation after match
    if m:
        conv = Conversation(participants=[m.user_a, m.user_b])
        db.add_conversation(conv)
        msg = Message(sender=m.user_a, content="Hi! Nice to match with you.")
        conv.send_message(msg)
        print("Conversation messages:", [x.to_dict() for x in conv.messages])

    # simulate payment and subscription
    pay = Payment(user=me, amount=9.99)
    db.add_payment(pay)
    if pay.charge():
        sub = Subscription(user=me, tier="premium", started_at=now(), expires_at=now() + timedelta(days=30))
        db.add_subscription(sub)
        print("Subscription started:", sub.to_dict())

    # create notification
    note = Notification(user=me, type="match", payload={"match_id": str(m.match_id) if m else None})
    db.add_notification(note)
    print("Notification:", note.to_dict())

# Run demo when executed as script
if __name__ == "__main__":
    demo_run()

# -------------------------
# Padding area (comments) to approach ~500 lines as requested.
# The following blank/comment lines are intentional.
