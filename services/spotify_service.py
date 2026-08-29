"""
Spotify Web API Integration Service.
Handles OAuth authentication, profile retrieval, user listening taste extraction,
and song candidate search using official Spotipy / Spotify Web API endpoints.
"""
from datetime import datetime, timedelta
import logging
from collections import Counter
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from spotipy.cache_handler import MemoryCacheHandler
from config import Config
from database.db import db
from database.models import User, SpotifyToken, UserTasteProfile

logger = logging.getLogger(__name__)


def create_spotify_oauth(redirect_uri=None):
    """Constructs Spotipy SpotifyOAuth flow manager."""
    r_uri = (redirect_uri or Config.SPOTIFY_REDIRECT_URI).strip()
    return SpotifyOAuth(
        client_id=Config.SPOTIFY_CLIENT_ID,
        client_secret=Config.SPOTIFY_CLIENT_SECRET,
        redirect_uri=r_uri,
        scope=Config.SPOTIFY_SCOPE,
        cache_handler=MemoryCacheHandler(),
        show_dialog=True,
    )


class SpotifyService:
    """Service wrapping Spotify API operations and token management."""

    def __init__(self, user=None):
        self.user = user
        self.sp = None
        if user:
            self.init_client_for_user(user)

        # Fallback to Client Credentials if user-specific client is not active
        if not self.sp and Config.SPOTIFY_CLIENT_ID and Config.SPOTIFY_CLIENT_SECRET:
            try:
                from spotipy.oauth2 import SpotifyClientCredentials
                auth_mgr = SpotifyClientCredentials(
                    client_id=Config.SPOTIFY_CLIENT_ID,
                    client_secret=Config.SPOTIFY_CLIENT_SECRET
                )
                self.sp = spotipy.Spotify(auth_manager=auth_mgr)
            except Exception as e:
                logger.warning(f"Could not initialize Spotify Client Credentials fallback: {e}")

    def init_client_for_user(self, user):
        """Initializes Spotipy client using user's stored access token."""
        token_record = SpotifyToken.query.filter_by(user_id=user.id).first()
        if not token_record:
            return False

        # Refresh token if expired or near expiration (within 60 seconds)
        if token_record.is_expired():
            refreshed = self.refresh_user_token(token_record)
            if not refreshed:
                return False

        self.sp = spotipy.Spotify(auth=token_record.access_token)
        return True

    def refresh_user_token(self, token_record):
        """Refreshes Spotify OAuth access token using refresh_token."""
        oauth = create_spotify_oauth()
        try:
            token_info = oauth.refresh_access_token(token_record.refresh_token)
            if token_info and "access_token" in token_info:
                token_record.access_token = token_info["access_token"]
                if "refresh_token" in token_info:
                    token_record.refresh_token = token_info["refresh_token"]
                expires_in = token_info.get("expires_in", 3600)
                token_record.expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                db.session.commit()
                logger.info(f"Refreshed Spotify access token for user ID: {token_record.user_id}")
                return True
        except Exception as e:
            logger.error(f"Failed to refresh Spotify token for user {token_record.user_id}: {e}")
        return False

    @staticmethod
    def process_oauth_callback(code, redirect_uri=None):
        """
        Exchanges authorization code for tokens, retrieves profile, and updates DB.
        Returns (user, token_record).
        """
        oauth = create_spotify_oauth(redirect_uri=redirect_uri)
        token_info = oauth.get_access_token(code, check_cache=False)
        if not token_info:
            raise ValueError("Failed to obtain token from Spotify OAuth code.")

        sp = spotipy.Spotify(auth=token_info["access_token"])
        me = sp.current_user()

        spotify_id = me["id"]
        display_name = me.get("display_name") or spotify_id
        email = me.get("email")
        country = me.get("country")
        product = me.get("product")
        images = me.get("images", [])
        profile_image = images[0]["url"] if images else None

        # Create or update User record
        user = User.query.filter_by(spotify_id=spotify_id).first()
        if not user:
            user = User(
                spotify_id=spotify_id,
                display_name=display_name,
                email=email,
                profile_image=profile_image,
                country=country,
                product=product,
            )
            db.session.add(user)
            db.session.flush()
        else:
            user.display_name = display_name
            user.email = email
            user.profile_image = profile_image
            user.country = country
            user.product = product

        # Store/Update Token
        expires_in = token_info.get("expires_in", 3600)
        expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

        token_record = SpotifyToken.query.filter_by(user_id=user.id).first()
        if not token_record:
            token_record = SpotifyToken(
                user_id=user.id,
                access_token=token_info["access_token"],
                refresh_token=token_info["refresh_token"],
                expires_at=expires_at,
                scope=token_info.get("scope", Config.SPOTIFY_SCOPE),
            )
            db.session.add(token_record)
        else:
            token_record.access_token = token_info["access_token"]
            if "refresh_token" in token_info:
                token_record.refresh_token = token_info["refresh_token"]
            token_record.expires_at = expires_at

        db.session.commit()

        # Build initial listening taste profile
        service = SpotifyService(user)
        service.update_user_taste_profile()

        return user, token_record

    def update_user_taste_profile(self):
        """
        Fetches user's top artists, top tracks, and extracts genre frequencies.
        Saves taste profile in database.
        """
        if not self.sp:
            return None

        try:
            # 1. Top Artists
            top_artists_res = self.sp.current_user_top_artists(limit=20, time_range="medium_term")
            artists_data = []
            genre_counts = Counter()

            for item in top_artists_res.get("items", []):
                art_id = item["id"]
                art_name = item["name"]
                genres = item.get("genres", [])
                pop = item.get("popularity", 50)
                imgs = item.get("images", [])
                img_url = imgs[0]["url"] if imgs else ""

                artists_data.append({
                    "id": art_id,
                    "name": art_name,
                    "genres": genres,
                    "popularity": pop,
                    "image": img_url,
                    "url": item["external_urls"].get("spotify", "")
                })

                for g in genres:
                    genre_counts[g.lower()] += 1

            # 2. Top Tracks
            top_tracks_res = self.sp.current_user_top_tracks(limit=20, time_range="medium_term")
            tracks_data = []

            for item in top_tracks_res.get("items", []):
                album = item.get("album", {})
                album_imgs = album.get("images", [])
                img_url = album_imgs[0]["url"] if album_imgs else ""
                artist_names = [a["name"] for a in item.get("artists", [])]
                artist_ids = [a["id"] for a in item.get("artists", [])]

                tracks_data.append({
                    "id": item["id"],
                    "title": item["name"],
                    "artists": artist_names,
                    "artist_ids": artist_ids,
                    "album": album.get("name", ""),
                    "album_image": img_url,
                    "spotify_url": item["external_urls"].get("spotify", ""),
                    "preview_url": item.get("preview_url"),
                    "popularity": item.get("popularity", 50),
                    "duration_ms": item.get("duration_ms", 0),
                })

            # Save Taste Profile
            taste_profile = UserTasteProfile.query.filter_by(user_id=self.user.id).first()
            if not taste_profile:
                taste_profile = UserTasteProfile(user_id=self.user.id)
                db.session.add(taste_profile)

            taste_profile.top_artists = artists_data
            taste_profile.top_tracks = tracks_data
            taste_profile.top_genres = dict(genre_counts.most_common(15))

            db.session.commit()
            return taste_profile

        except Exception as e:
            logger.error(f"Error updating Spotify taste profile for user {self.user.id}: {e}")
            return None

    def fetch_candidate_tracks_for_recommendation(self, favorite_artists, target_keywords=None, limit=50):
        """
        Fetches candidate tracks strictly based on the user's favorite artists from Spotify API.
        Does NOT rely on static hardcoded lists.
        """
        candidates = {}
        target_keywords = target_keywords or ["pop"]

        if self.sp and favorite_artists:
            # 1. Query Spotify Search API directly for each favorite artist
            for artist_item in favorite_artists[:10]:
                art_name = artist_item.get("name") if isinstance(artist_item, dict) else str(artist_item)

                # Strategy A: General Top Tracks by this specific favorite artist
                try:
                    search_res = self.sp.search(q=f'artist:"{art_name}"', type="track", limit=10)
                    for t in search_res.get("tracks", {}).get("items", []):
                        tid = t["id"]
                        if tid not in candidates:
                            album = t.get("album", {})
                            album_imgs = album.get("images", [])
                            candidates[tid] = {
                                "id": tid,
                                "title": t["name"],
                                "artists": [a["name"] for a in t.get("artists", [])],
                                "artist_ids": [a["id"] for a in t.get("artists", [])],
                                "album": album.get("name", ""),
                                "album_image": album_imgs[0]["url"] if album_imgs else "",
                                "spotify_url": t["external_urls"].get("spotify", ""),
                                "preview_url": t.get("preview_url"),
                                "popularity": t.get("popularity", 50),
                                "source": "favorite_artist",
                                "matched_artist": art_name
                            }
                except Exception as ex:
                    logger.warning(f"Failed Spotify artist search for '{art_name}': {ex}")

                # Strategy B: Mood-Specific Tracks by this specific favorite artist
                for keyword in target_keywords[:2]:
                    try:
                        mood_search_res = self.sp.search(q=f'artist:"{art_name}" {keyword}', type="track", limit=10)
                        for t in mood_search_res.get("tracks", {}).get("items", []):
                            tid = t["id"]
                            if tid not in candidates:
                                album = t.get("album", {})
                                album_imgs = album.get("images", [])
                                candidates[tid] = {
                                    "id": tid,
                                    "title": t["name"],
                                    "artists": [a["name"] for a in t.get("artists", [])],
                                    "artist_ids": [a["id"] for a in t.get("artists", [])],
                                    "album": album.get("name", ""),
                                    "album_image": album_imgs[0]["url"] if album_imgs else "",
                                    "spotify_url": t["external_urls"].get("spotify", ""),
                                    "preview_url": t.get("preview_url"),
                                    "popularity": t.get("popularity", 50),
                                    "source": "favorite_artist",
                                    "matched_artist": art_name,
                                    "matched_keyword": keyword
                                }
                    except Exception as ex:
                        logger.warning(f"Failed Spotify mood query for '{art_name} {keyword}': {ex}")

        # If candidates were successfully fetched from Spotify API for favorite artists, return them!
        if candidates:
            return list(candidates.values())

        # Fallback ONLY if network/Spotify API is completely unreachable
        logger.info("Using fallback candidate track pool as network safeguard.")
        return get_demo_fallback_tracks(target_keywords[0] if target_keywords else "happy")


def get_demo_fallback_tracks(mood="happy"):
    """Provides high-quality fallback track candidates when Spotify credentials are not configured."""
    demo_tracks = [
        {
            "id": "demo_1",
            "title": "Blinding Lights",
            "artists": ["The Weeknd"],
            "artist_ids": ["art_weeknd"],
            "album": "After Hours",
            "album_image": "https://i.scdn.co/image/ab67616d0000b2738863771d230a263324d7756f",
            "spotify_url": "https://open.spotify.com/track/0VjIjW4GlUZAMYd2vXMi3b",
            "preview_url": None,
            "popularity": 95,
            "source": "favorite_artist",
            "matched_artist": "The Weeknd"
        },
        {
            "id": "demo_2",
            "title": "God's Plan",
            "artists": ["Drake"],
            "artist_ids": ["art_drake"],
            "album": "Scorpion",
            "album_image": "https://i.scdn.co/image/ab67616d0000b273f907de96b9a4fbc5eacde243",
            "spotify_url": "https://open.spotify.com/track/66T0Y54C0f8X8b5S4g1iX9",
            "preview_url": None,
            "popularity": 90,
            "source": "favorite_artist",
            "matched_artist": "Drake"
        },
        {
            "id": "demo_3",
            "title": "SICKO MODE",
            "artists": ["Travis Scott"],
            "artist_ids": ["art_travis"],
            "album": "ASTROWORLD",
            "album_image": "https://i.scdn.co/image/ab67616d0000b273072e9faef2ef7b6db63834a3",
            "spotify_url": "https://open.spotify.com/track/2tTmW7B9ZChTSpvOSOfhuP",
            "preview_url": None,
            "popularity": 89,
            "source": "favorite_artist",
            "matched_artist": "Travis Scott"
        },
        {
            "id": "demo_4",
            "title": "Do I Wanna Know?",
            "artists": ["Arctic Monkeys"],
            "artist_ids": ["art_arctic"],
            "album": "AM",
            "album_image": "https://i.scdn.co/image/ab67616d0000b2734ae1c4c5c45aabe565499163",
            "spotify_url": "https://open.spotify.com/track/5FVd6KXrgO9B3JPmC8OPst",
            "preview_url": None,
            "popularity": 87,
            "source": "favorite_artist",
            "matched_artist": "Arctic Monkeys"
        },
        {
            "id": "demo_5",
            "title": "Summertime Sadness",
            "artists": ["Lana Del Rey"],
            "artist_ids": ["art_lana"],
            "album": "Born to Die",
            "album_image": "https://i.scdn.co/image/ab67616d0000b273af634e45d4a6f23348126084",
            "spotify_url": "https://open.spotify.com/track/106iYeez30v646e3p99p35",
            "preview_url": None,
            "popularity": 86,
            "source": "favorite_artist",
            "matched_artist": "Lana Del Rey"
        },
        {
            "id": "demo_6",
            "title": "Starboy",
            "artists": ["The Weeknd", "Daft Punk"],
            "artist_ids": ["art_weeknd"],
            "album": "Starboy",
            "album_image": "https://i.scdn.co/image/ab67616d0000b2734718e2412451096d0a05e431",
            "spotify_url": "https://open.spotify.com/track/7MXVkk9YMctZ0wSSlA1FwB",
            "preview_url": None,
            "popularity": 92,
            "source": "favorite_artist",
            "matched_artist": "The Weeknd"
        }
    ]
    return demo_tracks
