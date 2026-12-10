--
-- PostgreSQL database dump
--

-- Dumped from database version 15.4 (Debian 15.4-1.pgdg110+1)
-- Dumped by pg_dump version 15.4 (Debian 15.4-1.pgdg110+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: tiger; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA tiger;


ALTER SCHEMA tiger OWNER TO postgres;

--
-- Name: tiger_data; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA tiger_data;


ALTER SCHEMA tiger_data OWNER TO postgres;

--
-- Name: topology; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA topology;


ALTER SCHEMA topology OWNER TO postgres;

--
-- Name: SCHEMA topology; Type: COMMENT; Schema: -; Owner: postgres
--

COMMENT ON SCHEMA topology IS 'PostGIS Topology schema';


--
-- Name: fuzzystrmatch; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS fuzzystrmatch WITH SCHEMA public;


--
-- Name: EXTENSION fuzzystrmatch; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION fuzzystrmatch IS 'determine similarities and distance between strings';


--
-- Name: postgis; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA public;


--
-- Name: EXTENSION postgis; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION postgis IS 'PostGIS geometry and geography spatial types and functions';


--
-- Name: postgis_tiger_geocoder; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS postgis_tiger_geocoder WITH SCHEMA tiger;


--
-- Name: EXTENSION postgis_tiger_geocoder; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION postgis_tiger_geocoder IS 'PostGIS tiger geocoder and reverse geocoder';


--
-- Name: postgis_topology; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS postgis_topology WITH SCHEMA topology;


--
-- Name: EXTENSION postgis_topology; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION postgis_topology IS 'PostGIS topology spatial types and functions';


--
-- Name: hazardtype; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.hazardtype AS ENUM (
    'CYCLONE',
    'COASTAL_FLOOD',
    'HIGH_WAVE',
    'STORM_SURGE',
    'TSUNAMI',
    'EROSION',
    'OTHER',
    'HIGH_TIDE',
    'ROUGH_SEA',
    'OIL_SPILL',
    'FLOATING_DEBRIS',
    'STRONG_WINDS'
);


ALTER TYPE public.hazardtype OWNER TO postgres;

--
-- Name: reportstatus; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.reportstatus AS ENUM (
    'PENDING',
    'AI_PROCESSING',
    'VERIFIED',
    'NEEDS_HUMAN_REVIEW',
    'REJECTED',
    'EXPIRED'
);


ALTER TYPE public.reportstatus OWNER TO postgres;

--
-- Name: risklevel; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.risklevel AS ENUM (
    'LOW',
    'MODERATE',
    'HIGH',
    'EXTREME'
);


ALTER TYPE public.risklevel OWNER TO postgres;

--
-- Name: severitylevel; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.severitylevel AS ENUM (
    'LOW',
    'MEDIUM',
    'HIGH',
    'EXTREME'
);


ALTER TYPE public.severitylevel OWNER TO postgres;

--
-- Name: userrole; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.userrole AS ENUM (
    'SUPER_ADMIN',
    'ADMIN',
    'MODERATOR',
    'AUTHORITY',
    'CITIZEN',
    'FISHERMAN',
    'VOLUNTEER'
);


ALTER TYPE public.userrole OWNER TO postgres;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alerts; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.alerts (
    id integer NOT NULL,
    title character varying NOT NULL,
    description character varying NOT NULL,
    hazard_type public.hazardtype NOT NULL,
    severity public.severitylevel NOT NULL,
    center_latitude double precision NOT NULL,
    center_longitude double precision NOT NULL,
    radius_km double precision NOT NULL,
    target_region_name character varying,
    is_active boolean NOT NULL,
    created_by_user_id integer,
    created_at timestamp without time zone NOT NULL,
    expires_at timestamp without time zone
);


ALTER TABLE public.alerts OWNER TO postgres;

--
-- Name: alerts_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.alerts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.alerts_id_seq OWNER TO postgres;

--
-- Name: alerts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.alerts_id_seq OWNED BY public.alerts.id;


--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.audit_logs (
    id integer NOT NULL,
    actor_user_id integer,
    action character varying NOT NULL,
    target_entity character varying NOT NULL,
    entity_id character varying NOT NULL,
    previous_state_json character varying,
    new_state_json character varying,
    ip_address character varying,
    user_agent character varying,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.audit_logs OWNER TO postgres;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.audit_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.audit_logs_id_seq OWNER TO postgres;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.audit_logs_id_seq OWNED BY public.audit_logs.id;


--
-- Name: cyclone_tracks; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.cyclone_tracks (
    id integer NOT NULL,
    cyclone_id character varying NOT NULL,
    name character varying NOT NULL,
    "timestamp" timestamp without time zone NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    max_wind_speed_knots double precision NOT NULL,
    central_pressure_hpa double precision NOT NULL,
    category character varying NOT NULL,
    movement_speed_kmh double precision,
    movement_direction_deg double precision,
    is_forecast_point boolean NOT NULL
);


ALTER TABLE public.cyclone_tracks OWNER TO postgres;

--
-- Name: cyclone_tracks_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.cyclone_tracks_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.cyclone_tracks_id_seq OWNER TO postgres;

--
-- Name: cyclone_tracks_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.cyclone_tracks_id_seq OWNED BY public.cyclone_tracks.id;


--
-- Name: event_sources; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.event_sources (
    id integer NOT NULL,
    event_id integer NOT NULL,
    source_type character varying NOT NULL,
    source_id integer NOT NULL,
    confidence_score double precision NOT NULL,
    evidence_note character varying,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.event_sources OWNER TO postgres;

--
-- Name: event_sources_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.event_sources_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.event_sources_id_seq OWNER TO postgres;

--
-- Name: event_sources_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.event_sources_id_seq OWNED BY public.event_sources.id;


--
-- Name: hazard_events; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.hazard_events (
    id integer NOT NULL,
    hazard_type public.hazardtype NOT NULL,
    severity public.severitylevel NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    location_name character varying,
    confidence_score double precision NOT NULL,
    source_count integer NOT NULL,
    title character varying NOT NULL,
    description character varying,
    status character varying NOT NULL,
    start_time timestamp without time zone,
    last_updated timestamp without time zone NOT NULL,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.hazard_events OWNER TO postgres;

--
-- Name: hazard_events_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.hazard_events_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.hazard_events_id_seq OWNER TO postgres;

--
-- Name: hazard_events_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.hazard_events_id_seq OWNED BY public.hazard_events.id;


--
-- Name: hazard_reports; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.hazard_reports (
    id integer NOT NULL,
    user_id integer NOT NULL,
    hazard_type public.hazardtype NOT NULL,
    severity public.severitylevel NOT NULL,
    description character varying NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    location_name character varying,
    status public.reportstatus NOT NULL,
    ai_confidence_score double precision NOT NULL,
    crowd_confidence_score double precision NOT NULL,
    weather_validated boolean NOT NULL,
    coins_rewarded integer NOT NULL,
    moderator_notes character varying,
    verified_by_user_id integer,
    created_at timestamp without time zone NOT NULL,
    updated_at timestamp without time zone NOT NULL
);


ALTER TABLE public.hazard_reports OWNER TO postgres;

--
-- Name: hazard_reports_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.hazard_reports_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.hazard_reports_id_seq OWNER TO postgres;

--
-- Name: hazard_reports_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.hazard_reports_id_seq OWNED BY public.hazard_reports.id;


--
-- Name: model_registry; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.model_registry (
    id integer NOT NULL,
    model_name character varying NOT NULL,
    version character varying NOT NULL,
    hazard_type public.hazardtype NOT NULL,
    accuracy double precision NOT NULL,
    "precision" double precision NOT NULL,
    recall double precision NOT NULL,
    f1_score double precision NOT NULL,
    model_path character varying NOT NULL,
    is_active boolean NOT NULL,
    trained_at timestamp without time zone NOT NULL
);


ALTER TABLE public.model_registry OWNER TO postgres;

--
-- Name: model_registry_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.model_registry_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.model_registry_id_seq OWNER TO postgres;

--
-- Name: model_registry_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.model_registry_id_seq OWNED BY public.model_registry.id;


--
-- Name: news_articles; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.news_articles (
    id integer NOT NULL,
    title character varying NOT NULL,
    source_publisher character varying NOT NULL,
    article_url character varying NOT NULL,
    content_snippet character varying NOT NULL,
    detected_hazard public.hazardtype,
    extracted_location character varying,
    latitude double precision,
    longitude double precision,
    urgency_score double precision NOT NULL,
    severity public.severitylevel NOT NULL,
    is_breaking boolean NOT NULL,
    published_at timestamp without time zone,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.news_articles OWNER TO postgres;

--
-- Name: news_articles_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.news_articles_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.news_articles_id_seq OWNER TO postgres;

--
-- Name: news_articles_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.news_articles_id_seq OWNED BY public.news_articles.id;


--
-- Name: notifications; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.notifications (
    id integer NOT NULL,
    user_id integer NOT NULL,
    alert_id integer,
    title character varying NOT NULL,
    message character varying NOT NULL,
    channel character varying NOT NULL,
    is_read boolean NOT NULL,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.notifications OWNER TO postgres;

--
-- Name: notifications_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.notifications_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.notifications_id_seq OWNER TO postgres;

--
-- Name: notifications_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.notifications_id_seq OWNED BY public.notifications.id;


--
-- Name: ocean_data; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.ocean_data (
    id integer NOT NULL,
    "timestamp" timestamp without time zone NOT NULL,
    station_id character varying,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    sea_surface_temp double precision,
    wave_height double precision,
    wave_period double precision,
    current_velocity double precision,
    salinity double precision
);


ALTER TABLE public.ocean_data OWNER TO postgres;

--
-- Name: ocean_data_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.ocean_data_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.ocean_data_id_seq OWNER TO postgres;

--
-- Name: ocean_data_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.ocean_data_id_seq OWNED BY public.ocean_data.id;


--
-- Name: predictions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.predictions (
    id integer NOT NULL,
    hazard_type public.hazardtype NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    location_name character varying,
    probability double precision NOT NULL,
    risk_level public.risklevel NOT NULL,
    model_name character varying NOT NULL,
    model_version character varying NOT NULL,
    features_json character varying,
    explanation_json character varying,
    "timestamp" timestamp without time zone NOT NULL
);


ALTER TABLE public.predictions OWNER TO postgres;

--
-- Name: predictions_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.predictions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.predictions_id_seq OWNER TO postgres;

--
-- Name: predictions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.predictions_id_seq OWNED BY public.predictions.id;


--
-- Name: report_media; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.report_media (
    id integer NOT NULL,
    report_id integer NOT NULL,
    media_url character varying NOT NULL,
    media_type character varying NOT NULL,
    file_hash character varying,
    perceptual_hash character varying,
    cv_labels character varying,
    is_duplicate boolean NOT NULL,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.report_media OWNER TO postgres;

--
-- Name: report_media_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.report_media_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.report_media_id_seq OWNER TO postgres;

--
-- Name: report_media_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.report_media_id_seq OWNED BY public.report_media.id;


--
-- Name: risk_zones; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.risk_zones (
    id integer NOT NULL,
    zone_name character varying NOT NULL,
    center_latitude double precision NOT NULL,
    center_longitude double precision NOT NULL,
    radius_km double precision NOT NULL,
    cyclone_risk double precision NOT NULL,
    flood_risk double precision NOT NULL,
    wave_risk double precision NOT NULL,
    storm_surge_risk double precision NOT NULL,
    composite_risk_score double precision NOT NULL,
    overall_risk_level public.risklevel NOT NULL,
    active_hazard_count integer NOT NULL,
    updated_at timestamp without time zone NOT NULL
);


ALTER TABLE public.risk_zones OWNER TO postgres;

--
-- Name: risk_zones_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.risk_zones_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.risk_zones_id_seq OWNER TO postgres;

--
-- Name: risk_zones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.risk_zones_id_seq OWNED BY public.risk_zones.id;


--
-- Name: social_media_posts; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.social_media_posts (
    id integer NOT NULL,
    platform character varying NOT NULL,
    post_id character varying NOT NULL,
    author character varying,
    content character varying NOT NULL,
    detected_hazard public.hazardtype,
    extracted_location character varying,
    latitude double precision,
    longitude double precision,
    sentiment_score double precision NOT NULL,
    urgency_score double precision NOT NULL,
    severity public.severitylevel NOT NULL,
    post_timestamp timestamp without time zone,
    created_at timestamp without time zone NOT NULL
);


ALTER TABLE public.social_media_posts OWNER TO postgres;

--
-- Name: social_media_posts_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.social_media_posts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.social_media_posts_id_seq OWNER TO postgres;

--
-- Name: social_media_posts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.social_media_posts_id_seq OWNED BY public.social_media_posts.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.users (
    uuid character varying NOT NULL,
    email character varying NOT NULL,
    full_name character varying,
    role public.userrole NOT NULL,
    is_active boolean NOT NULL,
    phone_number character varying,
    trust_score double precision NOT NULL,
    coins integer NOT NULL,
    total_reports integer NOT NULL,
    verified_reports integer NOT NULL,
    id integer NOT NULL,
    hashed_password character varying NOT NULL,
    created_at timestamp without time zone NOT NULL,
    updated_at timestamp without time zone NOT NULL
);


ALTER TABLE public.users OWNER TO postgres;

--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.users_id_seq OWNER TO postgres;

--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: weather_data; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.weather_data (
    id integer NOT NULL,
    "timestamp" timestamp without time zone NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    location_name character varying,
    temperature double precision,
    humidity double precision,
    pressure double precision,
    wind_speed double precision,
    wind_direction double precision,
    rainfall double precision,
    wave_height double precision,
    wave_period double precision,
    tide_level double precision
);


ALTER TABLE public.weather_data OWNER TO postgres;

--
-- Name: weather_data_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.weather_data_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.weather_data_id_seq OWNER TO postgres;

--
-- Name: weather_data_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.weather_data_id_seq OWNED BY public.weather_data.id;


--
-- Name: alerts id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.alerts ALTER COLUMN id SET DEFAULT nextval('public.alerts_id_seq'::regclass);


--
-- Name: audit_logs id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs ALTER COLUMN id SET DEFAULT nextval('public.audit_logs_id_seq'::regclass);


--
-- Name: cyclone_tracks id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cyclone_tracks ALTER COLUMN id SET DEFAULT nextval('public.cyclone_tracks_id_seq'::regclass);


--
-- Name: event_sources id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.event_sources ALTER COLUMN id SET DEFAULT nextval('public.event_sources_id_seq'::regclass);


--
-- Name: hazard_events id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_events ALTER COLUMN id SET DEFAULT nextval('public.hazard_events_id_seq'::regclass);


--
-- Name: hazard_reports id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_reports ALTER COLUMN id SET DEFAULT nextval('public.hazard_reports_id_seq'::regclass);


--
-- Name: model_registry id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.model_registry ALTER COLUMN id SET DEFAULT nextval('public.model_registry_id_seq'::regclass);


--
-- Name: news_articles id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.news_articles ALTER COLUMN id SET DEFAULT nextval('public.news_articles_id_seq'::regclass);


--
-- Name: notifications id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications ALTER COLUMN id SET DEFAULT nextval('public.notifications_id_seq'::regclass);


--
-- Name: ocean_data id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.ocean_data ALTER COLUMN id SET DEFAULT nextval('public.ocean_data_id_seq'::regclass);


--
-- Name: predictions id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.predictions ALTER COLUMN id SET DEFAULT nextval('public.predictions_id_seq'::regclass);


--
-- Name: report_media id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.report_media ALTER COLUMN id SET DEFAULT nextval('public.report_media_id_seq'::regclass);


--
-- Name: risk_zones id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.risk_zones ALTER COLUMN id SET DEFAULT nextval('public.risk_zones_id_seq'::regclass);


--
-- Name: social_media_posts id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_media_posts ALTER COLUMN id SET DEFAULT nextval('public.social_media_posts_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Name: weather_data id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather_data ALTER COLUMN id SET DEFAULT nextval('public.weather_data_id_seq'::regclass);


--
-- Data for Name: alerts; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.alerts (id, title, description, hazard_type, severity, center_latitude, center_longitude, radius_km, target_region_name, is_active, created_by_user_id, created_at, expires_at) FROM stdin;
\.


--
-- Data for Name: audit_logs; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.audit_logs (id, actor_user_id, action, target_entity, entity_id, previous_state_json, new_state_json, ip_address, user_agent, created_at) FROM stdin;
\.


--
-- Data for Name: cyclone_tracks; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.cyclone_tracks (id, cyclone_id, name, "timestamp", latitude, longitude, max_wind_speed_knots, central_pressure_hpa, category, movement_speed_kmh, movement_direction_deg, is_forecast_point) FROM stdin;
\.


--
-- Data for Name: event_sources; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.event_sources (id, event_id, source_type, source_id, confidence_score, evidence_note, created_at) FROM stdin;
1	1	HAZARD_REPORT	1	0	\N	2026-09-13 19:39:33.835657
2	1	SOCIAL_MEDIA	1	0.2	\N	2026-09-13 20:21:43.751749
3	1	HAZARD_REPORT	2	0.25	Report #2: Flood water has entered the coastal road near Mumbai.	2026-09-13 20:53:41.64012
4	1	SOCIAL_MEDIA	2	0.2	Social post #2: Flood water has entered the coastal road near Mumbai.	2026-09-13 20:56:27.153001
6	2	HAZARD_REPORT	3	0	Report #3: Strong cyclone conditions reported near the Mumbai coastline. Heavy winds and rough sea conditions observed.	2026-09-14 12:15:58.172293
7	3	HAZARD_REPORT	4	0	Report #4: Seawater has entered the coastal road after heavy waves. Flooding is increasing near the shoreline.	2026-09-14 12:20:18.607389
8	4	HAZARD_REPORT	5	0	Report #5: Extremely high waves are striking the shoreline and damaging the coastal promenade.	2026-09-14 12:24:09.725911
9	5	HAZARD_REPORT	6	0.5	Report #6: Strong abnormal sea waves observed along the coastline. Water level is rising rapidly and coastal residents are reporting unusual wave activity.	2026-09-14 13:19:07.860144
10	6	SOCIAL_MEDIA	4	0.55	Social post #4: Tsunami warning near Mumbai coast. Unusual tsunami waves and rapidly rising sea water are being reported along the Mumbai coastline.	2026-09-14 15:59:07.530229
11	7	SOCIAL_MEDIA	5	0.2	Social post #5: Coastal flood water is entering the Mumbai coastal road. Sea water is rising rapidly and flooding the road.	2026-09-14 16:32:15.892715
12	7	HAZARD_REPORT	7	0.5	Report #7: Coastal flood water is entering the Mumbai coastal road. Sea water is rising rapidly and flooding the road.	2026-09-14 16:37:49.699457
13	7	SOCIAL_MEDIA	6	0.2	Social post #6: Coastal flood water is entering the Mumbai coastal road. Sea water is rising rapidly and flooding the road.	2026-09-14 16:39:57.567626
14	7	SOCIAL_MEDIA	7	0.2	Social post #7: Flood water is covering parts of the Mumbai coastal road. Sea water has entered the roadway and traffic is becoming difficult.	2026-09-14 16:44:18.717314
15	7	SOCIAL_MEDIA	8	0.2	Social post #8: Heavy seawater flooding is being observed near the Mumbai coastline. Coastal roads are affected and residents are reporting rising water levels.	2026-09-14 16:44:28.452477
16	8	HAZARD_REPORT	8	0.5	Report #8: Type of Material: Crude oil, diesel, heavy fuel oil, lubricant, or hazardous mixture.\n\nEstimated Quantity: Approximate volume released (in gallons, liters, barrels, or metric tons).\n\nCurrent Status: Ongoing active leak or contained at the source.	2026-09-17 10:33:53.906786
17	9	HAZARD_REPORT	9	0.5	Report #9: buyvuvyvub	2026-09-17 10:46:41.487295
18	10	HAZARD_REPORT	10	0.5	Report #10: ycvuub	2026-09-17 11:47:25.723578
19	9	HAZARD_REPORT	11	0.5	Report #11: Seawater is entering the coastal road and water level is rising rapidly.	2026-09-17 11:50:25.164381
20	11	HAZARD_REPORT	12	0.5	Report #12: abdcovaovnefia	2026-09-19 09:11:47.049738
21	12	HAZARD_REPORT	13	0.5	Report #13: Strong winds refer to sustained high-velocity atmospheric air currents or violent, unpredictable gusts that significantly exceed normal weather conditions. In coastal environments, strong winds are typically generated by steep atmospheric pressure gradients associated with severe weather systems such as cyclones, tropical storms, or squall lines.	2026-09-21 13:12:00.123327
22	13	SOCIAL_MEDIA	39	0.35	Social post #39: A strong mid-latitude cyclone underneath a deep upper-level GOA trough is resulting in nice weather over Western Washington. Who would've thought? This system will not impact us in the PNW. #wawx	2026-09-21 19:53:22.074355
23	14	SOCIAL_MEDIA	40	0.2	Social post #40: In March 2023, Cyclone Yaku and a coastal El Niño in the typically dry region of northwestern Peru caused extreme precipitation, flooding, and landslides. Shortly after came a dengue epidemic, with cases exceeding recent averages by tenfold. Were they linked?\n\nwww.npr.org/sections/goa...	2026-09-21 19:53:22.105598
24	15	SOCIAL_MEDIA	41	0.2	Social post #41: Did your feed promise AI news but show something else? Real headlines today. PM Modi unveiled a 77 foot Ram statue in Goa. India sent aid to Sri Lanka after Cyclone Ditwah. Hong Kong fire killed 128. Thailand floods killed 145. Deepfake about Sonam Wangchuk was false.	2026-09-21 19:53:22.124812
25	16	SOCIAL_MEDIA	42	0.2	Social post #42: India\n\n'Revealing alarming statistics about Arabian Sea weather patterns, Soumya Dutta, an international climate change expert and Co-Convener of (SAPACC) said, the Arabian Sea was not cyclone prone, but in the last 15 yrs the cyclones in the Sea have grown 100%'\n\nwww.heraldgoa.in/goa/goa/arab...	2026-09-21 19:53:22.142095
26	17	SOCIAL_MEDIA	43	0.35	Social post #43: Cyclone Shakti: Mumbai, Goa on Alert! Stay Safe, Stay Informed\n\nOkay, here's the article based on your instructions. ```html Hey there! If you live in Mumbai, Goa, or somewhere nearby, you’ve probably heard some rumblings about the weather. Maybe your mom’s been extra worried, or your friends are…	2026-09-21 19:53:22.159589
27	18	SOCIAL_MEDIA	44	0.35	Social post #44: Cyclone Shakti Alert: Mumbai, Goa, Prep for Rain & Strong Winds!\n\nHey there, Mumbaikars and Goans! Planning that beach trip or just chilling at home, right? But wait up! The weather's about to get a little crazy. Cyclone Shakti is brewing in the Arabian Sea, and the India Meteorological Department…	2026-09-21 19:53:22.176491
28	19	SOCIAL_MEDIA	46	0.35	Social post #46: #Invest93A NW of #Goa, SW of #Mumbai has MDT chance of becoming Tropical #cyclone in 3 days in #ArabianSea\n#Maharashtra #India interests to watch closely due to possible #Flooding Rains/ #Mudslides\n#Wxx #Wxtwitter #BlueSkywx #tropicswx #CycloneShakhti #Shakhti #93A	2026-09-21 19:53:22.197533
29	20	SOCIAL_MEDIA	48	0.35	Social post #48: #Invest93A NW of #Goa, SW of #Mumbai has HIGH chance of becoming Tropical #cyclone in 7 days in #ArabianSea\n#Maharashtra #Gujarat #India, SE #Pakistan interests to watch closely due to possible #Flooding Rains/ #Mudslides\n#Wxx #Wxtwitter #BlueSkywx #tropicswx #CycloneShakhti #Shakhti #93A	2026-09-21 19:53:22.217106
30	21	SOCIAL_MEDIA	54	1	Social post #54: ZX81 WEATHER WALL 30 JUL 12:02Z. ALERT: FLASH FLOOD WARNING IN NEW YORK, SAN FRANCISC; 3 MAJOR FIRES BIG GRASS, MORRILL, BEAR TRAP; DANGEROUS HEAT 41C CAIRO, 37C BEIJING, 37C TASHKENT; HOT NIGHT 26C TOKYO, 26C MUMBAI, 25C SANTO DOMING; TROPICAL NIGHT 23C TEHRAN +4 MORE. 100 ZX81S ON WATCH.	2026-09-22 13:34:51.680494
31	22	SOCIAL_MEDIA	55	0.2	Social post #55: Cyclone Montha: How are cyclones formed? How are hurricanes named? What does the word Montha mean?\n\nimage credits(abplive) Mumbai : Cyclone 'Montha' formed in the Bay of Bengal (Cyclone Montha) Now it has started to take an intense form. of Indian Meteorological Department (IMD) According to…	2026-09-22 13:34:51.705099
32	23	SOCIAL_MEDIA	57	0.35	Social post #57: IMD releases Cyclone ‘Shakti’ for Maharashtra; Heavy rains are expected until October 7\n\nThe conditions of the sea are very rough, with the rough sea are expected along the coast of the northern Maharashtra until October 5. Photo Credit: PTI The Indian Meteorological Department (IMD) released…	2026-09-22 13:34:51.727001
33	24	SOCIAL_MEDIA	58	0.2	Social post #58: Cyclone Shakti: What will be the impact? Government Maharashtra Problems Instructions for Preparation Tech Word News\n\nCyclone Shakti: With regard to Cyclone Shakti, the Indian Meteorological Department (IMD) predicted heavy rains for Maharashtra, Tamil Nadu, which made the authorities to issue a…	2026-09-22 13:34:51.743386
34	25	SOCIAL_MEDIA	76	0.2	Social post #76: #Cyclone #Odisha #AndraPradesh\n\nearth.nullschool.net#current/wind...	2026-09-22 15:55:41.474132
35	26	SOCIAL_MEDIA	83	0.2	Social post #83: Nepal floods pose biggest test yet for UN climate loss and damage fund\n->Nature | More on "Nepal floods and climate funding" at BigEarthData.ai | #Climate #Flood	2026-09-22 16:07:55.675774
36	21	SOCIAL_MEDIA	85	0.2	Social post #85: Coastal flooding reported near Mumbai shoreline. Sea water is entering the coastal road.\nflooding\nq = flooding\nlimit = 10\ncoastal flooding Mumbai	2026-09-22 16:18:10.773485
37	27	SOCIAL_MEDIA	88	0.2	Social post #88: Heavy waves reported near Goa. Several boats are having difficulty offshore.\nq = waves\nlimit = 10	2026-09-22 16:24:02.972089
38	27	SOCIAL_MEDIA	92	0.2	Social post #92: Heavy waves reported near Goa. Several boats are having difficulty offshore.	2026-09-22 16:24:03.000181
39	28	SOCIAL_MEDIA	96	0.2	Social post #96: Storm surge flooding reported near Odisha coast. Coastal water levels are rising rapidly.\nq = storm surge\nlimit = 10	2026-09-22 16:40:18.923428
40	29	SOCIAL_MEDIA	115	0.55	Social post #115: Tsunami warning reported near Chennai coast. Coastal communities are advised to move to safer areas.\nq = tsunami\nlimit = 10	2026-09-22 16:45:01.289307
41	30	SOCIAL_MEDIA	127	0.2	Social post #127: Coastal erosion reported near Goa. Shoreline is rapidly losing sand after strong wave activity.\nq = erosion\nlimit = 10	2026-09-22 16:49:00.785418
42	31	SOCIAL_MEDIA	135	0.2	Social post #135: High tide flooding reported near Mumbai coast. Seawater is entering the coastal road.\nq = tide\nlimit = 10	2026-09-22 16:53:11.876743
43	27	SOCIAL_MEDIA	155	0.7	Social post #155: Rough sea conditions reported near Goa. Fishermen are advised to avoid going offshore due to dangerous waves.\nq = rough sea\nlimit = 10	2026-09-22 17:09:12.13647
44	27	SOCIAL_MEDIA	164	0.7	Social post #164: Rough sea conditions reported near Goa. Fishermen are advised to avoid going offshore due to dangerous waves.	2026-09-22 17:14:41.165962
45	32	HAZARD_REPORT	14	0.5	Report #14: flood near by road	2026-09-23 17:07:09.485785
\.


--
-- Data for Name: hazard_events; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.hazard_events (id, hazard_type, severity, latitude, longitude, location_name, confidence_score, source_count, title, description, status, start_time, last_updated, created_at) FROM stdin;
1	COASTAL_FLOOD	HIGH	18.94	72.82	Mumbai Coastal Road	0.5	5	Coastal Flood detected	Sea water is flooding the coastal road near Mumbai.\nModerator notes: Verified during Stage 7 moderator testing.	VERIFIED	2026-09-13 19:39:33.783954	2026-09-13 21:31:20.34177	2026-09-13 19:39:33.828404
6	TSUNAMI	HIGH	18.922	72.8347	Mumbai	0.55	1	Tsunami detected	Tsunami warning near Mumbai coast. Unusual tsunami waves and rapidly rising sea water are being reported along the Mumbai coastline.	VERIFIED	2026-09-14 15:59:07.458	2026-09-14 15:59:07.543038	2026-09-14 15:59:07.519563
2	CYCLONE	MEDIUM	19.076	72.8777	Mumbai Coast Test Area	0	1	Cyclone detected	Strong cyclone conditions reported near the Mumbai coastline. Heavy winds and rough sea conditions observed.\nModerator notes: uvu	VERIFIED	2026-09-14 12:15:58.077323	2026-09-14 12:15:58.180521	2026-09-14 12:15:58.161199
3	COASTAL_FLOOD	HIGH	19.0178	72.8173	Worli Coastal Road Test Area	0	1	Coastal Flood detected	Seawater has entered the coastal road after heavy waves. Flooding is increasing near the shoreline.	REJECTED	2026-09-14 12:20:18.579621	2026-09-14 12:20:18.611296	2026-09-14 12:20:18.603531
4	HIGH_WAVE	HIGH	19.033	73.0297	Navi Mumbai Coastal Test Area	0	1	High Wave detected	Extremely high waves are striking the shoreline and damaging the coastal promenade.\nModerator notes: Evidence reviewed and event confirmed as a coastal hazard.	VERIFIED	2026-09-14 12:24:09.710085	2026-09-14 12:24:09.729253	2026-09-14 12:24:09.722228
16	CYCLONE	LOW	15	70	Arabian Sea	0.2	1	Cyclone detected	India\n\n'Revealing alarming statistics about Arabian Sea weather patterns, Soumya Dutta, an international climate change expert and Co-Convener of (SAPACC) said, the Arabian Sea was not cyclone prone, but in the last 15 yrs the cyclones in the Sea have grown 100%'\n\nwww.heraldgoa.in/goa/goa/arab...	DETECTED	2025-07-08 11:12:18.401	2026-09-21 19:53:22.146429	2026-09-21 19:53:22.137964
5	TSUNAMI	HIGH	19.02	72.81	Mumbai Coastal Test Area 2	0.5	1	Tsunami detected	Strong abnormal sea waves observed along the coastline. Water level is rising rapidly and coastal residents are reporting unusual wave activity.	VERIFIED	2026-09-14 13:19:07.781068	2026-09-14 13:19:07.870059	2026-09-14 13:19:07.843197
7	COASTAL_FLOOD	LOW	18.922	72.8347	Mumbai	0.75	5	Coastal Flood detected	Coastal flood water is entering the Mumbai coastal road. Sea water is rising rapidly and flooding the road.	VERIFIED	2026-09-14 16:32:15.867	2026-09-14 16:44:28.457367	2026-09-14 16:32:15.888112
12	STRONG_WINDS	HIGH	18.56552790464404	73.874987114086	\N	0.5	1	Strong Winds detected	Strong winds refer to sustained high-velocity atmospheric air currents or violent, unpredictable gusts that significantly exceed normal weather conditions. In coastal environments, strong winds are typically generated by steep atmospheric pressure gradients associated with severe weather systems such as cyclones, tropical storms, or squall lines.	VERIFIED	2026-09-21 13:12:00.003385	2026-09-21 13:12:00.147573	2026-09-21 13:12:00.096714
13	CYCLONE	MEDIUM	15.2993	74.124	Goa	0.35	1	Cyclone detected	A strong mid-latitude cyclone underneath a deep upper-level GOA trough is resulting in nice weather over Western Washington. Who would've thought? This system will not impact us in the PNW. #wawx	DETECTED	2026-09-19 13:43:53.191	2026-09-21 19:53:22.086162	2026-09-21 19:53:22.062887
9	COASTAL_FLOOD	HIGH	18.56553	73.874986	\N	0.6	2	Coastal Flood detected	buyvuvyvub	REJECTED	2026-09-17 10:46:41.362251	2026-09-17 11:50:25.177161	2026-09-17 10:46:41.459041
8	CYCLONE	MEDIUM	18.565530995360163	73.8749852807685	Bombay	0.5	1	Cyclone detected	Type of Material: Crude oil, diesel, heavy fuel oil, lubricant, or hazardous mixture.\n\nEstimated Quantity: Approximate volume released (in gallons, liters, barrels, or metric tons).\n\nCurrent Status: Ongoing active leak or contained at the source.	VERIFIED	2026-09-17 10:33:53.612836	2026-09-17 10:33:53.935821	2026-09-17 10:33:53.870895
10	STORM_SURGE	LOW	18.565530995360163	73.8749852807685	lm	0.5	1	Storm Surge detected	ycvuub	VERIFIED	2026-09-17 11:47:25.620042	2026-09-17 11:47:25.738709	2026-09-17 11:47:25.698222
11	STORM_SURGE	HIGH	18.56553479002686	73.87498685474978	\N	0.5	1	Storm Surge detected	abdcovaovnefia\nModerator notes: Not too much harmful	VERIFIED	2026-09-19 09:11:46.956525	2026-09-19 09:11:47.062012	2026-09-19 09:11:47.03092
14	CYCLONE	LOW	15.2993	74.124	Goa	0.2	1	Cyclone detected	In March 2023, Cyclone Yaku and a coastal El Niño in the typically dry region of northwestern Peru caused extreme precipitation, flooding, and landslides. Shortly after came a dengue epidemic, with cases exceeding recent averages by tenfold. Were they linked?\n\nwww.npr.org/sections/goa...	DETECTED	2026-03-18 15:03:55.901	2026-09-21 19:53:22.111099	2026-09-21 19:53:22.100689
15	CYCLONE	LOW	20.5937	78.9629	India	0.2	1	Cyclone detected	Did your feed promise AI news but show something else? Real headlines today. PM Modi unveiled a 77 foot Ram statue in Goa. India sent aid to Sri Lanka after Cyclone Ditwah. Hong Kong fire killed 128. Thailand floods killed 145. Deepfake about Sonam Wangchuk was false.	DETECTED	2025-11-29 09:04:43.637	2026-09-21 19:53:22.12881	2026-09-21 19:53:22.120433
17	CYCLONE	MEDIUM	18.922	72.8347	Mumbai	0.35	1	Cyclone detected	Cyclone Shakti: Mumbai, Goa on Alert! Stay Safe, Stay Informed\n\nOkay, here's the article based on your instructions. ```html Hey there! If you live in Mumbai, Goa, or somewhere nearby, you’ve probably heard some rumblings about the weather. Maybe your mom’s been extra worried, or your friends are…	DETECTED	2025-05-26 06:01:35	2026-09-21 19:53:22.163197	2026-09-21 19:53:22.154948
18	CYCLONE	MEDIUM	15	70	Arabian Sea	0.35	1	Cyclone detected	Cyclone Shakti Alert: Mumbai, Goa, Prep for Rain & Strong Winds!\n\nHey there, Mumbaikars and Goans! Planning that beach trip or just chilling at home, right? But wait up! The weather's about to get a little crazy. Cyclone Shakti is brewing in the Arabian Sea, and the India Meteorological Department…	DETECTED	2025-05-26 05:14:25	2026-09-21 19:53:22.180745	2026-09-21 19:53:22.172389
19	CYCLONE	MEDIUM	19.7515	75.7139	Maharashtra	0.35	1	Cyclone detected	#Invest93A NW of #Goa, SW of #Mumbai has MDT chance of becoming Tropical #cyclone in 3 days in #ArabianSea\n#Maharashtra #India interests to watch closely due to possible #Flooding Rains/ #Mudslides\n#Wxx #Wxtwitter #BlueSkywx #tropicswx #CycloneShakhti #Shakhti #93A	DETECTED	2025-05-23 09:48:46.482	2026-09-21 19:53:22.201373	2026-09-21 19:53:22.193403
20	CYCLONE	MEDIUM	19.7515	75.7139	Maharashtra	0.35	1	Cyclone detected	#Invest93A NW of #Goa, SW of #Mumbai has HIGH chance of becoming Tropical #cyclone in 7 days in #ArabianSea\n#Maharashtra #Gujarat #India, SE #Pakistan interests to watch closely due to possible #Flooding Rains/ #Mudslides\n#Wxx #Wxtwitter #BlueSkywx #tropicswx #CycloneShakhti #Shakhti #93A	DETECTED	2025-05-22 09:10:19.656	2026-09-21 19:53:22.22074	2026-09-21 19:53:22.213025
22	CYCLONE	LOW	18.922	72.8347	Mumbai	0.2	1	Cyclone detected	Cyclone Montha: How are cyclones formed? How are hurricanes named? What does the word Montha mean?\n\nimage credits(abplive) Mumbai : Cyclone 'Montha' formed in the Bay of Bengal (Cyclone Montha) Now it has started to take an intense form. of Indian Meteorological Department (IMD) According to…	DETECTED	2025-10-28 14:56:06	2026-09-22 13:34:51.710363	2026-09-22 13:34:51.698535
21	COASTAL_FLOOD	EXTREME	18.922	72.8347	Mumbai	1	2	Coastal Flood detected	ZX81 WEATHER WALL 30 JUL 12:02Z. ALERT: FLASH FLOOD WARNING IN NEW YORK, SAN FRANCISC; 3 MAJOR FIRES BIG GRASS, MORRILL, BEAR TRAP; DANGEROUS HEAT 41C CAIRO, 37C BEIJING, 37C TASHKENT; HOT NIGHT 26C TOKYO, 26C MUMBAI, 25C SANTO DOMING; TROPICAL NIGHT 23C TEHRAN +4 MORE. 100 ZX81S ON WATCH.	DETECTED	2026-07-30 12:02:31.268	2026-09-22 16:18:10.780753	2026-09-22 13:34:51.670512
23	CYCLONE	MEDIUM	19.7515	75.7139	Maharashtra	0.35	1	Cyclone detected	IMD releases Cyclone ‘Shakti’ for Maharashtra; Heavy rains are expected until October 7\n\nThe conditions of the sea are very rough, with the rough sea are expected along the coast of the northern Maharashtra until October 5. Photo Credit: PTI The Indian Meteorological Department (IMD) released…	DETECTED	2025-10-04 13:52:03	2026-09-22 13:34:51.731121	2026-09-22 13:34:51.723221
24	CYCLONE	LOW	19.7515	75.7139	Maharashtra	0.2	1	Cyclone detected	Cyclone Shakti: What will be the impact? Government Maharashtra Problems Instructions for Preparation Tech Word News\n\nCyclone Shakti: With regard to Cyclone Shakti, the Indian Meteorological Department (IMD) predicted heavy rains for Maharashtra, Tamil Nadu, which made the authorities to issue a…	DETECTED	2025-10-04 11:12:28	2026-09-22 13:34:51.746881	2026-09-22 13:34:51.739547
25	CYCLONE	LOW	20.9517	85.0985	Odisha	0.2	1	Cyclone detected	#Cyclone #Odisha #AndraPradesh\n\nearth.nullschool.net#current/wind...	DETECTED	2026-09-22 15:13:47.414	2026-09-22 15:55:41.48448	2026-09-22 15:55:41.465015
26	COASTAL_FLOOD	LOW	28.3949	84.124	Nepal	0.2	1	Coastal Flood detected	Nepal floods pose biggest test yet for UN climate loss and damage fund\n->Nature | More on "Nepal floods and climate funding" at BigEarthData.ai | #Climate #Flood	DETECTED	2026-09-22 16:01:46.64851	2026-09-22 16:07:55.680175	2026-09-22 16:07:55.671224
28	STORM_SURGE	LOW	20.9517	85.0985	Odisha	0.2	1	Storm Surge detected	Storm surge flooding reported near Odisha coast. Coastal water levels are rising rapidly.\nq = storm surge\nlimit = 10	DETECTED	2026-09-22 16:38:37.765	2026-09-22 16:40:18.928014	2026-09-22 16:40:18.917807
29	TSUNAMI	HIGH	13.0827	80.2707	Chennai	0.55	1	Tsunami detected	Tsunami warning reported near Chennai coast. Coastal communities are advised to move to safer areas.\nq = tsunami\nlimit = 10	DETECTED	2026-09-22 16:42:56.453	2026-09-22 16:45:01.29312	2026-09-22 16:45:01.283611
30	EROSION	LOW	15.2993	74.124	Goa	0.2	1	Erosion detected	Coastal erosion reported near Goa. Shoreline is rapidly losing sand after strong wave activity.\nq = erosion\nlimit = 10	DETECTED	2026-09-22 16:47:17.501	2026-09-22 16:49:00.789647	2026-09-22 16:49:00.779885
31	HIGH_TIDE	LOW	18.922	72.8347	Mumbai	0.2	1	High Tide detected	High tide flooding reported near Mumbai coast. Seawater is entering the coastal road.\nq = tide\nlimit = 10	DETECTED	2026-09-22 16:51:48.206	2026-09-22 16:53:11.881399	2026-09-22 16:53:11.871057
27	HIGH_WAVE	LOW	15.2993	74.124	Goa	0.9	4	High Wave detected	Heavy waves reported near Goa. Several boats are having difficulty offshore.\nq = waves\nlimit = 10	DETECTED	2026-09-22 16:21:35.283	2026-09-22 17:14:41.177517	2026-09-22 16:24:02.967943
32	COASTAL_FLOOD	MEDIUM	18.565535528701762	73.87499122184106	\N	0.5	1	Coastal Flood detected	flood near by road	DETECTED	2026-09-23 17:07:09.304855	2026-09-23 17:07:09.515825	2026-09-23 17:07:09.435936
\.


--
-- Data for Name: hazard_reports; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.hazard_reports (id, user_id, hazard_type, severity, description, latitude, longitude, location_name, status, ai_confidence_score, crowd_confidence_score, weather_validated, coins_rewarded, moderator_notes, verified_by_user_id, created_at, updated_at) FROM stdin;
1	1	COASTAL_FLOOD	HIGH	Sea water is flooding the coastal road near Mumbai.	18.94	72.82	Mumbai Coastal Road	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-13 19:39:33.783954	2026-09-13 19:39:33.815381
2	3	COASTAL_FLOOD	HIGH	Flood water has entered the coastal road near Mumbai.	18.95	72.83	Mumbai Coastal Road Test Area	NEEDS_HUMAN_REVIEW	0.6	25	f	0	\N	\N	2026-09-13 20:53:41.599852	2026-09-13 20:53:41.629362
3	3	CYCLONE	MEDIUM	Strong cyclone conditions reported near the Mumbai coastline. Heavy winds and rough sea conditions observed.	19.076	72.8777	Mumbai Coast Test Area	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-14 12:15:58.077323	2026-09-14 12:15:58.145892
4	3	COASTAL_FLOOD	HIGH	Seawater has entered the coastal road after heavy waves. Flooding is increasing near the shoreline.	19.0178	72.8173	Worli Coastal Road Test Area	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-14 12:20:18.579621	2026-09-14 12:20:18.596882
5	3	HIGH_WAVE	HIGH	Extremely high waves are striking the shoreline and damaging the coastal promenade.	19.033	73.0297	Navi Mumbai Coastal Test Area	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-14 12:24:09.710085	2026-09-14 12:24:09.718266
6	3	TSUNAMI	HIGH	Strong abnormal sea waves observed along the coastline. Water level is rising rapidly and coastal residents are reporting unusual wave activity.	19.02	72.81	Mumbai Coastal Test Area 2	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-14 13:19:07.781068	2026-09-14 13:19:07.830066
7	3	COASTAL_FLOOD	HIGH	Coastal flood water is entering the Mumbai coastal road. Sea water is rising rapidly and flooding the road.	18.922	72.8347	Mumbai	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-14 16:37:49.66322	2026-09-14 16:37:49.693997
8	3	CYCLONE	MEDIUM	Type of Material: Crude oil, diesel, heavy fuel oil, lubricant, or hazardous mixture.\n\nEstimated Quantity: Approximate volume released (in gallons, liters, barrels, or metric tons).\n\nCurrent Status: Ongoing active leak or contained at the source.	18.565530995360163	73.8749852807685	Bombay	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-17 10:33:53.612836	2026-09-17 10:33:53.8314
9	3	COASTAL_FLOOD	HIGH	buyvuvyvub	18.56553	73.874986	\N	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-17 10:46:41.362251	2026-09-17 10:46:41.433275
10	3	STORM_SURGE	LOW	ycvuub	18.565530995360163	73.8749852807685	lm	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-17 11:47:25.620042	2026-09-17 11:47:25.676189
11	3	COASTAL_FLOOD	HIGH	Seawater is entering the coastal road and water level is rising rapidly.	18.5655941	73.8750466	mumbai	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-17 11:50:25.130099	2026-09-17 11:50:25.150473
12	3	STORM_SURGE	HIGH	abdcovaovnefia	18.56553479002686	73.87498685474978	\N	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-19 09:11:46.956525	2026-09-19 09:11:47.007013
13	3	STRONG_WINDS	HIGH	Strong winds refer to sustained high-velocity atmospheric air currents or violent, unpredictable gusts that significantly exceed normal weather conditions. In coastal environments, strong winds are typically generated by steep atmospheric pressure gradients associated with severe weather systems such as cyclones, tropical storms, or squall lines.	18.56552790464404	73.874987114086	\N	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-21 13:12:00.003385	2026-09-21 13:12:00.055803
14	3	COASTAL_FLOOD	MEDIUM	flood near by road	18.565535528701762	73.87499122184106	\N	NEEDS_HUMAN_REVIEW	0.5	0	f	0	\N	\N	2026-09-23 17:07:09.304855	2026-09-23 17:07:09.394437
\.


--
-- Data for Name: model_registry; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.model_registry (id, model_name, version, hazard_type, accuracy, "precision", recall, f1_score, model_path, is_active, trained_at) FROM stdin;
\.


--
-- Data for Name: news_articles; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.news_articles (id, title, source_publisher, article_url, content_snippet, detected_hazard, extracted_location, latitude, longitude, urgency_score, severity, is_breaking, published_at, created_at) FROM stdin;
\.


--
-- Data for Name: notifications; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.notifications (id, user_id, alert_id, title, message, channel, is_read, created_at) FROM stdin;
\.


--
-- Data for Name: ocean_data; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.ocean_data (id, "timestamp", station_id, latitude, longitude, sea_surface_temp, wave_height, wave_period, current_velocity, salinity) FROM stdin;
\.


--
-- Data for Name: predictions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.predictions (id, hazard_type, latitude, longitude, location_name, probability, risk_level, model_name, model_version, features_json, explanation_json, "timestamp") FROM stdin;
\.


--
-- Data for Name: report_media; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.report_media (id, report_id, media_url, media_type, file_hash, perceptual_hash, cv_labels, is_duplicate, created_at) FROM stdin;
1	8	/static/8_1000_F_1312729115_b2Odm7REMm7NV4ySju3W38dfzn7WPU0d.jpg	image	\N	ccceccc889e46033	\N	f	2026-09-17 10:33:54.207902
2	9	/static/9_1000_F_1312729115_b2Odm7REMm7NV4ySju3W38dfzn7WPU0d.jpg	image	\N	ccceccc889e46033	\N	t	2026-09-17 10:46:41.685463
3	10	/static/10_storm-surge-spectacle-water-crashing-over-bridge-during-hurricane-harvey-generative-ai-photo.jpg	image	\N	fbf3d431e8c45c7e	\N	f	2026-09-17 11:47:25.945452
4	11	/static/11_image-tsunami-waves-city.webp	image	\N	b4606092b5a7860c	\N	f	2026-09-17 11:50:25.484188
5	12	/static/12_pexels-dephshot-13104055.jpg	image	\N	6c2d6de4b41636d4	\N	f	2026-09-19 09:11:47.436173
6	13	/static/13_dhCW7uZps6vAXZjSywJEQC.jpg	image	\N	d081211360644878	\N	f	2026-09-21 13:12:00.333702
7	14	/static/14_pexels-dephshot-13104055.jpg	image	\N	6c2d6de4b41636d4	\N	f	2026-09-23 17:07:09.957176
\.


--
-- Data for Name: risk_zones; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.risk_zones (id, zone_name, center_latitude, center_longitude, radius_km, cyclone_risk, flood_risk, wave_risk, storm_surge_risk, composite_risk_score, overall_risk_level, active_hazard_count, updated_at) FROM stdin;
\.


--
-- Data for Name: social_media_posts; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.social_media_posts (id, platform, post_id, author, content, detected_hazard, extracted_location, latitude, longitude, sentiment_score, urgency_score, severity, post_timestamp, created_at) FROM stdin;
1	Twitter/X	stage7-test-002	mumbai_coastal_observer	Sea water is flooding the coastal road near Mumbai.	COASTAL_FLOOD	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-13 20:21:43.699904	2026-09-13 20:21:43.703167
2	Twitter/X	stage7-evidence-test-001	mumbai_coastal_observer	Flood water has entered the coastal road near Mumbai.	COASTAL_FLOOD	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-13 20:56:27.137513	2026-09-13 20:56:27.138407
4	Twitter/X	stage7-tsunami-correlation-001	stage7_test_user	Tsunami warning near Mumbai coast. Unusual tsunami waves and rapidly rising sea water are being reported along the Mumbai coastline.	TSUNAMI	Mumbai	18.922	72.8347	-0.4	0.55	HIGH	2026-09-14 15:59:07.458	2026-09-14 15:59:07.500649
5	Twitter/X	stage7-correlation-mumbai-flood-001	stage7_test_user	Coastal flood water is entering the Mumbai coastal road. Sea water is rising rapidly and flooding the road.	COASTAL_FLOOD	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-14 16:32:15.867	2026-09-14 16:32:15.877883
6	Twitter/X	stage7-correlation-fresh-001	stage7_test_user	Coastal flood water is entering the Mumbai coastal road. Sea water is rising rapidly and flooding the road.	COASTAL_FLOOD	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-14 16:39:57.546	2026-09-14 16:39:57.556382
7	Twitter/X	stage7-final-social-001	coastal_observer_01	Flood water is covering parts of the Mumbai coastal road. Sea water has entered the roadway and traffic is becoming difficult.	COASTAL_FLOOD	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-14 16:44:18.687	2026-09-14 16:44:18.701003
8	Twitter/X	stage7-final-social-002	mumbai_coast_watch	Heavy seawater flooding is being observed near the Mumbai coastline. Coastal roads are affected and residents are reporting rising water levels.	COASTAL_FLOOD	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-14 16:44:28.438	2026-09-14 16:44:28.445299
9	Bluesky	at://did:plc:bcmgsy5zrnmqlrkt4tu4uzbr/app.bsky.feed.post/3mw2dajmrb32e	fogolf.bsky.social	Blow for pathways as Asian Tour cancels Q-School\n\nhttps://www.fogolf.com/1394201/blow-for-pathways-as-asian-tour-cancels-q-school/\n\nThe Asian Tour has announced that it has cancelled its Qualifying School for the 2027 season. Following the…	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:20:08	2026-09-21 18:21:55.115341
10	Bluesky	at://did:plc:7jlvoljxwjtnooxrrfn6bawx/app.bsky.feed.post/3mw2daab5rs2l	nuvemilustra.bsky.social	Gebte eu vou comprar um Nintendo switch nem q eu precise trabalhar 2x mais	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:20:01.533	2026-09-21 18:21:55.129365
11	Bluesky	at://did:plc:drjzqph6cewzg36qvl6pgz4j/app.bsky.feed.post/3mw2d7azqdk2r	elen-jayne.northsky.social	Watching Cold Storage as @unquixoticq.bsky.social hasn't seen it and I think Q needs to watch Liam Nieson literally phone in a performance in a zombie movie.	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-21 18:19:28.793	2026-09-21 18:21:55.133565
12	Bluesky	at://did:plc:hzgxybpungsqerpnmeiwgy7s/app.bsky.feed.post/3mw2d6hxod22y	caidecaraporaqui.bsky.social	Hoje tive que apagar minha outra conta pq descobri q a esposa da ex tava me stalkeando e ela não quis me dizer o @ dela. Como isso aqui eh aberto pra geral, achei melhor só apagar. Já basta ela tentando imitar como eu me visto. Como eu vivo tbem eh demais.	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:19:02.514	2026-09-21 18:21:55.137762
13	Bluesky	at://did:plc:yez4yhxtluedxntqnnjhnivn/app.bsky.feed.post/3mw2d6gyra22j	apexreschool.bsky.social	September HOA Forum - Understanding Powers of Colorado HOAs \nThe HOA Information & Resource Center invites you to join in for a presentation and Q&A session\n🚨 Details: \nDate:        Friday, September 25, 2026\nTime:        1:00 p.m. - 2:00 p.m. (MT)\nWebinar Registration: buff.ly/URF3Gjo	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:19:00.921	2026-09-21 18:21:55.14206
14	Bluesky	at://did:plc:zvncubjridh3yl2gps5d7vyq/app.bsky.feed.post/3mw2d67qt6s2l	teteeeeee.bsky.social	acho q era essa aqui!! kkk\narchiveofourown.org/works/848216...	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:18:53.904	2026-09-21 18:21:55.146148
15	Bluesky	at://did:plc:imlayc4som5ehg7bp2jeb2by/app.bsky.feed.post/3mw2d5wjc5s23	comuna420.bsky.social	no centro da cova pés que transplantei na guerilha. nas marcações em azul sementes q brotaram do cultivo do verão anterior espontaneamente	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:18:44.192	2026-09-21 18:21:55.149805
16	Bluesky	at://did:plc:2ucve4mjs754welcpufakumg/app.bsky.feed.post/3mw2d5vxnpc24	leostringer6.bsky.social	I would like to write a book about The US great division \n& ask a test group of 200\nregistered Democrats & MAGA the same series of approx 100 Q: regarding \nUS Govt , It's history & our Constitution ect..\n\nThe results would be staggering \n\nThey've built an army of The Soft Minded of the USA.	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:18:43.637	2026-09-21 18:21:55.153822
17	Bluesky	at://did:plc:fntw2v5nzzenaudj2putmws5/app.bsky.feed.post/3mw2d56f2ak2g	kathytsuyemura1.bsky.social	NIGIRI SUSHI HISTORY, ORIGIN\nEmerged in Edo, modern Tokyo, 1820s or 1830s as a fast, convenient food for the urban population, a hand-pressed sushi with seafood atop vinegared rice\nA cultural icon of Japanese cuisine, emphasizing freshness, simplicity, seasonality\nwww.bing.com/search?q=NIG...	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:18:18.908	2026-09-21 18:21:55.157674
18	Bluesky	at://did:plc:7heo5wlsg4vt7node36ssqhk/app.bsky.feed.post/3mw2d4axehc2w	jose-ornati.bsky.social	acabo de intimarlos por X me dicen q se van a comunicar,asi todo los intime en 48 Hs. y me indican algunos q tendria q hacer una presentacion en Tribunales Federales,si alguien sabe mas,acepto sugerencias.	\N	\N	\N	\N	0	0.2	LOW	2026-09-21 18:17:48.053	2026-09-21 18:21:55.162271
19	Bluesky	at://did:plc:5pxp542seimyh5tcivlhrwhf/app.bsky.feed.post/3mw2cc7l76na2	disaster-bot.m.ai6yr.org.ap.brid.gy	#cyclones #typhoons #JTWC ABPW10 PGTW 210600\nMSGID/GENADMIN/JOINT TYPHOON WRNCEN PEARL HARBOR HI//\nSUBJ/SIGNIFICANT TROPICAL WEATHER ADVISORY FOR THE WESTERN AND SOUTH\nPACIFIC OCEANS/210600Z-220600ZSEP2026//\nREF/A/MSG/JOINT TYPHOON WRNCEN PEARL HARBOR […] \n\n[Original post on ai6yr.org]	CYCLONE	\N	\N	\N	0	0.35	MEDIUM	2026-09-21 18:03:08	2026-09-21 18:23:07.761903
20	Bluesky	at://did:plc:tpc42zt2y25vzh4a2djx5tvo/app.bsky.feed.post/3mw2a45izzv23	newshoundai.bsky.social	The Revenue Department, Police Department, and Fire and Rescue Services were directed to identify areas likely to receive heavy rainfall and to relocate residents to safe cyclone shelters if necessary. Village administrative officials were instructed to conduct continuous monitoring and move	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 17:24:03.016818	2026-09-21 18:23:07.769291
21	Bluesky	at://did:plc:lellbuyixr3t6uwgsgr2uxhu/app.bsky.feed.post/3mw27y5y2ts2s	magiusfox.bsky.social	4 days till my kilt arrives and I can go dance on the picnic table to this song. \nCyclone of the Druids.\n(I am being really generous using the term Dance here.)	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 17:21:49.486	2026-09-21 18:23:07.773152
22	Bluesky	at://did:plc:rqm24xqwp2icclalnecfdja5/app.bsky.feed.post/3mw26hoamac2y	willreader.bsky.social	weather.gc.ca/hurricane/tr...	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 16:54:42.381	2026-09-21 18:23:07.7766
23	Bluesky	at://did:plc:aurmefxl2s4lglfindwdlpy5/app.bsky.feed.post/3mw24wfrnis22	gspeng.bsky.social	Basis for the joke. Marco and Polo are both on the NHC 2026 tropical cyclone names list	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 16:27:09.326	2026-09-21 18:23:07.78081
24	Bluesky	at://did:plc:bmti5zuisk4qyeh4sp5opcce/app.bsky.feed.post/3mw24ohr5722y	brutumfulmen.bsky.social	Oof, yeah, the whole cyclone/typhoon season there has been AWFUL. 😞	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 16:22:42.978	2026-09-21 18:23:07.784311
25	Bluesky	at://did:plc:hdybahrgxw2q47gg3zl6gxff/app.bsky.feed.post/7maou4bp2phkz	vigiles.town	TROPICAL CYCLONE — Typhoon: Dujuan is active near Alaska and the Northern Mariana Islands.\n\nSustained winds: 70 kt. Moving NE at 20 kt. Latest tracked: Mon, Sep 21 at 5:00 AM PT.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 15:30:00.234378	2026-09-21 18:23:07.788703
26	Bluesky	at://did:plc:dddryp5exctp4pzxaod2xmki/app.bsky.feed.post/3mvzzl664qs2o	wxfront.bsky.social	"...the SHIPS rapid intensification index is showing percentages as high as I have ever seen them."\n\nVery noteworthy discussion about TS Polo this morning from NHC's @ericblake12.bsky.social.\n\nWe're about to see what happens when you put a tropical cyclone in nearly ideal conditions for growth.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 15:27:11.02	2026-09-21 18:23:07.793812
27	Bluesky	at://did:plc:rlpi44oq7v7i2u7h7xrlscrh/app.bsky.feed.post/3mvzyfwzkmy2j	lch.nws-bot.us	NHC issues Tropical Cyclone Discussion (TCD) at Sep 21, 3:00 PM GMT\r\nat Mon, 21 Sep 2026 14:52:07 +0000 via IEMbot\r\nAdditional Details Here.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 15:06:21	2026-09-21 18:23:07.797377
28	Bluesky	at://did:plc:jm7cj2x6ybu2vjtu6uq236du/app.bsky.feed.post/3mvzyfpz7w523	mob.nws-bot.us	NHC issues Tropical Cyclone Discussion (TCD) at Sep 21, 3:00 PM GMT\r\nat Mon, 21 Sep 2026 14:52:07 +0000 via IEMbot\r\nAdditional Details Here.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 15:06:14	2026-09-21 18:23:07.801158
29	Bluesky	at://did:plc:u7g3ox56lanys3sv6wciromg/app.bsky.feed.post/3mvyviqggxf62	scroll.in.web.brid.gy		\N	\N	\N	\N	0	0.2	LOW	2026-09-21 03:00:00	2026-09-21 18:26:25.158172
30	Bluesky	at://did:plc:wpnc73busuzhmekwe4ec54ug/app.bsky.feed.post/3mvyi2c2f222b	cyclonetracking.bsky.social	Invest #95B could develop into a tropical storm before making landfall in #India. Over the next 5 days though, the system will be a potentially MAJOR FLOOD THREAT to India and #Nepal!\n\n#cyclone	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-21 00:40:51.328	2026-09-21 18:26:25.162935
31	Bluesky	at://did:plc:wpnc73busuzhmekwe4ec54ug/app.bsky.feed.post/3mvgqce3hn22k	cyclonetracking.bsky.social	Unofficial #HCCTWO\n(1) #Norbert weakening\n(2,3) #15E and a CPAC depression form OTS\n(4) #90W likely to become a #typhoon near #Japan\n(5) A land depression may form over #India\n\n#wx #hurricane #cyclone #medicane	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-13 23:20:36.539	2026-09-21 18:26:25.166871
32	Bluesky	at://did:plc:logdxf6l7j6nne53nozha3kn/app.bsky.feed.post/3muycaohysc23	bejesus0.bsky.social	Fall hurricane readiness, active volcano to the west of India spread plumes across jakarta, westerly trade winds will carry heat and ash towards cyclone zones then towards southern zones. They always said talking about weather is a good neutral point. Hello florida	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-08 05:31:51.606	2026-09-21 18:26:25.170783
33	Bluesky	at://did:plc:wpnc73busuzhmekwe4ec54ug/app.bsky.feed.post/3muvbox76bk2q	cyclonetracking.bsky.social	Unofficial #HCCTWO\n(1) #Lowell nearing #Hawaii as a #hurricane\n(2,3) #Marie and #Karina weakening OTS\n(4) #Krovanh nearing #Japan\n(5) A land depression reforms over #India\n\n#wx #typhoon #cyclone	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-07 00:43:57.557	2026-09-21 18:26:25.174375
34	Bluesky	at://did:plc:wpnc73busuzhmekwe4ec54ug/app.bsky.feed.post/3musoycods22r	cyclonetracking.bsky.social	Unofficial #HCCTWO\n(1) #Lowell beginning to turn north towards W #Hawaii\n(2,3) #Marie and #Karine headed OTS\n(4) #Krovanh could be a MAJOR THREAT to #Japan\n(5) A land depression is now a RL over #India\n\n#wx #hurricane #typhoon #cyclone	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-06 00:03:51.007	2026-09-21 18:26:25.177816
35	Bluesky	at://did:plc:wpnc73busuzhmekwe4ec54ug/app.bsky.feed.post/3muq45gy66c2j	cyclonetracking.bsky.social	Unofficial #HCCTWO\n(1) #Lowell becomes a Category 5 threatening #Hawaii\n(2) #Marie beginning to weaken OTS\n(3) #Karina weakening OTS\n(4) #Krovanh a MAJOR THREAT to #Japan\n(5) A land depression continues over #India\n\n#wx #hurricane #typhoon #cyclone	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-04 23:21:22.722	2026-09-21 18:26:25.181344
36	Bluesky	at://did:plc:wpnc73busuzhmekwe4ec54ug/app.bsky.feed.post/3munvkiwha22k	cyclonetracking.bsky.social	Unofficial #HCCTWO\n(1) #Lowell is a possible MAJOR THREAT to #Hawaii\n(2) #Karina weaking OTS\n(3) #Marie strengthening OTS\n(4) #Krovanh delivering flooding to #Japan\n(5) A land depression is still moving over #India\n\n#wx #typhoon #cyclone #hurricane	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-04 02:18:05.303	2026-09-21 18:26:25.184578
37	Bluesky	at://did:plc:nui7jafyx7lemcsswwyculjc/app.bsky.feed.post/3mue6crq5z32u	behavecolpapers.bsky.social	Lagrangian tracking of the East India Coastal Current during winter 2024–2025: modulation by mesoscale eddies and tropical cyclone in the Bay of Bengal SciReports	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-08-31 05:28:12	2026-09-21 18:26:25.187731
38	Bluesky	at://did:plc:kkm7bcryhfgnupo4ub7nbiwr/app.bsky.feed.post/3mu2vusgpac2k	starfinder.bsky.social	This isn't Dolly.\n\nThis is a satellite image of Cyclone Amphan...in May of 2020...in the Bay of Bengal.\nOriginal story/image:\nwww.nytimes.com/2020/05/19/w...	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-08-27 13:03:15.784	2026-09-21 18:26:25.190957
39	Bluesky	at://did:plc:cc2wpgwcv3h3yyujamr3ivci/app.bsky.feed.post/3mvusumjrhk27	pugetstormwatch.bsky.social	A strong mid-latitude cyclone underneath a deep upper-level GOA trough is resulting in nice weather over Western Washington. Who would've thought? This system will not impact us in the PNW. #wawx	CYCLONE	Goa	15.2993	74.124	0	0.35	MEDIUM	2026-09-19 13:43:53.191	2026-09-21 19:53:22.031223
40	Bluesky	at://did:plc:kb7asicbolhe7ch3scmxhiv5/app.bsky.feed.post/3mhdr3h6gs224	malar0ne.bsky.social	In March 2023, Cyclone Yaku and a coastal El Niño in the typically dry region of northwestern Peru caused extreme precipitation, flooding, and landslides. Shortly after came a dengue epidemic, with cases exceeding recent averages by tenfold. Were they linked?\n\nwww.npr.org/sections/goa...	CYCLONE	Goa	15.2993	74.124	0	0.2	LOW	2026-03-18 15:03:55.901	2026-09-21 19:53:22.093805
41	Bluesky	at://did:plc:h5srb2fnnigpvgz6gxux6hkz/app.bsky.feed.post/3m6r26rkym32t	bluehatone.bsky.social	Did your feed promise AI news but show something else? Real headlines today. PM Modi unveiled a 77 foot Ram statue in Goa. India sent aid to Sri Lanka after Cyclone Ditwah. Hong Kong fire killed 128. Thailand floods killed 145. Deepfake about Sonam Wangchuk was false.	CYCLONE	India	20.5937	78.9629	0	0.2	LOW	2025-11-29 09:04:43.637	2026-09-21 19:53:22.115723
42	Bluesky	at://did:plc:irtuz5ga77wkpe3j4c5zjufi/app.bsky.feed.post/3lth66d64qk2p	serenaribena.bsky.social	India\n\n'Revealing alarming statistics about Arabian Sea weather patterns, Soumya Dutta, an international climate change expert and Co-Convener of (SAPACC) said, the Arabian Sea was not cyclone prone, but in the last 15 yrs the cyclones in the Sea have grown 100%'\n\nwww.heraldgoa.in/goa/goa/arab...	CYCLONE	Arabian Sea	15	70	0	0.2	LOW	2025-07-08 11:12:18.401	2026-09-21 19:53:22.13323
43	Bluesky	at://did:plc:akvg4wmxbisbgppscasqm22a/app.bsky.feed.post/3lq2ir6c7tj2e	thenewsaggregator.bsky.social	Cyclone Shakti: Mumbai, Goa on Alert! Stay Safe, Stay Informed\n\nOkay, here's the article based on your instructions. ```html Hey there! If you live in Mumbai, Goa, or somewhere nearby, you’ve probably heard some rumblings about the weather. Maybe your mom’s been extra worried, or your friends are…	CYCLONE	Mumbai	18.922	72.8347	0	0.35	MEDIUM	2025-05-26 06:01:35	2026-09-21 19:53:22.150331
44	Bluesky	at://did:plc:akvg4wmxbisbgppscasqm22a/app.bsky.feed.post/3lq2g4tpyur2x	thenewsaggregator.bsky.social	Cyclone Shakti Alert: Mumbai, Goa, Prep for Rain & Strong Winds!\n\nHey there, Mumbaikars and Goans! Planning that beach trip or just chilling at home, right? But wait up! The weather's about to get a little crazy. Cyclone Shakti is brewing in the Arabian Sea, and the India Meteorological Department…	CYCLONE	Arabian Sea	15	70	0	0.35	MEDIUM	2025-05-26 05:14:25	2026-09-21 19:53:22.167738
45	Bluesky	at://did:plc:lncm7cvl74pkypph5p22ebdl/app.bsky.feed.post/3lpvnmwdalu32	timesnownews.com.web.brid.gy		\N	\N	\N	\N	0	0.2	LOW	2025-05-24 07:38:50	2026-09-21 19:53:22.185053
46	Bluesky	at://did:plc:gqs3g2zvteivvmlu2ylmybb5/app.bsky.feed.post/3lpte2ma7gk24	weatherfanlin.bsky.social	#Invest93A NW of #Goa, SW of #Mumbai has MDT chance of becoming Tropical #cyclone in 3 days in #ArabianSea\n#Maharashtra #India interests to watch closely due to possible #Flooding Rains/ #Mudslides\n#Wxx #Wxtwitter #BlueSkywx #tropicswx #CycloneShakhti #Shakhti #93A	CYCLONE	Maharashtra	19.7515	75.7139	0	0.35	MEDIUM	2025-05-23 09:48:46.482	2026-09-21 19:53:22.189361
47	Bluesky	at://did:plc:o6ggjvnj4ze3mnrpnv5oravg/app.bsky.feed.post/3lprhcvnzk42q	longtail-news.bsky.social	Feed: "India Shipping News"\nPublished on Thursday, May 22, 2025	\N	India	20.5937	78.9629	0	0.2	LOW	2025-05-22 15:41:47.074676	2026-09-21 19:53:22.205226
48	Bluesky	at://did:plc:gqs3g2zvteivvmlu2ylmybb5/app.bsky.feed.post/3lpqrgwspo22e	weatherfanlin.bsky.social	#Invest93A NW of #Goa, SW of #Mumbai has HIGH chance of becoming Tropical #cyclone in 7 days in #ArabianSea\n#Maharashtra #Gujarat #India, SE #Pakistan interests to watch closely due to possible #Flooding Rains/ #Mudslides\n#Wxx #Wxtwitter #BlueSkywx #tropicswx #CycloneShakhti #Shakhti #93A	CYCLONE	Maharashtra	19.7515	75.7139	0	0.35	MEDIUM	2025-05-22 09:10:19.656	2026-09-21 19:53:22.209068
49	Bluesky	at://did:plc:jjadef6odyyz4c35w2rwiks3/app.bsky.feed.post/3mw4d4dmbj22i	tmrr-pc.bsky.social	Piercing Cyclone と #たま電\n\nDecodeの楽譜のバージョンが違っていてマジで困った。記憶が正しかったということだったので結構イメージで吹いてた結果、メロデイオンの鳴りがかなりよかった気がする。この曲暗譜してるの我ながらなかなかすごいな。\n続く「夜ふかし・夜あかし」も本番では結構いい感じに鳴ったと思ったんだけど録音聴くとチューニング若干低いっすね。歌はマジでむずかしいしやっぱり苦手だなあ。\nたま電のテーマは、ちゃんと楽譜書こうね。\n\nめちゃオモロな企画をしていたがお互い余裕なくて断念したのでいつかまたどこかで。	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 13:23:10.317	2026-09-22 13:31:18.745133
50	Bluesky	at://did:plc:yo32zg7kqrxgox7vut467aj6/app.bsky.feed.post/3mw4awm5wlc2i	zimmermanv66.bsky.social	www.sciencedaily.com/releases/202...	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 12:44:10.467	2026-09-22 13:31:18.7581
51	Bluesky	at://did:plc:5pxp542seimyh5tcivlhrwhf/app.bsky.feed.post/3mw46nc7dlo32	disaster-bot.m.ai6yr.org.ap.brid.gy	#cyclones #typhoons #JTWC ABPW10 PGTW 220900\nMSGID/GENADMIN/JOINT TYPHOON WRNCEN PEARL HARBOR HI//\nSUBJ/SIGNIFICANT TROPICAL WEATHER ADVISORY FOR THE WESTERN AND SOUTH\nPACIFIC OCEANS REISSUED/220900Z-230600ZSEP2026//\nREF/A/MSG/JOINT TYPHOON WRNCEN PEARL HARBOR […] \n\n[Original post on ai6yr.org]	CYCLONE	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 12:03:07	2026-09-22 13:31:18.762741
52	Bluesky	at://did:plc:ndkrskskahnhwkaiuqlhss6i/app.bsky.feed.post/3mw46hwawnc2r	marconaplesnews.bsky.social	🌀 Weekly Tropical Storm Tracker: Category 4 Polo Explodes in the Pacific as Atlantic Stays Quiet www.orbisweather.com/weekly-tropi...	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 12:00:10.257	2026-09-22 13:31:18.767454
53	Bluesky	at://did:plc:cxe3dd7kx7tkgelwuxminpii/app.bsky.feed.post/3mw44p7xkpc2s	starshipceltica.bsky.social	Cyclone Alerts 🌀 Atlantic, Indian & Pacific Oceans\nwww.nhc.noaa.gov\nwww.metoc.navy.mil/jtwc/jtwc.html	CYCLONE	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 11:28:27.829	2026-09-22 13:31:18.771652
54	Bluesky	at://did:plc:cnskmtepuznd5vawbkmgaecn/app.bsky.feed.post/3mrufgqddyt2m	zx81weatherreport.bsky.social	ZX81 WEATHER WALL 30 JUL 12:02Z. ALERT: FLASH FLOOD WARNING IN NEW YORK, SAN FRANCISC; 3 MAJOR FIRES BIG GRASS, MORRILL, BEAR TRAP; DANGEROUS HEAT 41C CAIRO, 37C BEIJING, 37C TASHKENT; HOT NIGHT 26C TOKYO, 26C MUMBAI, 25C SANTO DOMING; TROPICAL NIGHT 23C TEHRAN +4 MORE. 100 ZX81S ON WATCH.	COASTAL_FLOOD	Mumbai	18.922	72.8347	-0.4	1	EXTREME	2026-07-30 12:02:31.268	2026-09-22 13:34:51.652649
55	Bluesky	at://did:plc:wxa6punyhbru2kdqcvvguk3f/app.bsky.feed.post/3m4b6voijye2c	intimesnow.bsky.social	Cyclone Montha: How are cyclones formed? How are hurricanes named? What does the word Montha mean?\n\nimage credits(abplive) Mumbai : Cyclone 'Montha' formed in the Bay of Bengal (Cyclone Montha) Now it has started to take an intense form. of Indian Meteorological Department (IMD) According to…	CYCLONE	Mumbai	18.922	72.8347	0	0.2	LOW	2025-10-28 14:56:06	2026-09-22 13:34:51.694919
56	Bluesky	at://did:plc:6bvhdvgeqkj7nol2zodtqmww/app.bsky.feed.post/3m2f437t56h25	techwordnews.bsky.social	Warning of the weather! IMD emits heavy rains for these districts – check the prognosis for Delhi, Mumbai and other states | Tech Word News\n\nThe Indian Meteorological Department (IMD) issued a heavy rain warning on Sunday for several districts across the country, including Maharashtra, Gujarat and…	\N	Mumbai	18.922	72.8347	-0.4	0.55	HIGH	2025-10-04 17:25:46	2026-09-22 13:34:51.714872
57	Bluesky	at://did:plc:6bvhdvgeqkj7nol2zodtqmww/app.bsky.feed.post/3m2eq4zvimt2f	techwordnews.bsky.social	IMD releases Cyclone ‘Shakti’ for Maharashtra; Heavy rains are expected until October 7\n\nThe conditions of the sea are very rough, with the rough sea are expected along the coast of the northern Maharashtra until October 5. Photo Credit: PTI The Indian Meteorological Department (IMD) released…	CYCLONE	Maharashtra	19.7515	75.7139	0	0.35	MEDIUM	2025-10-04 13:52:03	2026-09-22 13:34:51.71863
58	Bluesky	at://did:plc:6bvhdvgeqkj7nol2zodtqmww/app.bsky.feed.post/3m2eh7pmx742a	techwordnews.bsky.social	Cyclone Shakti: What will be the impact? Government Maharashtra Problems Instructions for Preparation Tech Word News\n\nCyclone Shakti: With regard to Cyclone Shakti, the Indian Meteorological Department (IMD) predicted heavy rains for Maharashtra, Tamil Nadu, which made the authorities to issue a…	CYCLONE	Maharashtra	19.7515	75.7139	0	0.2	LOW	2025-10-04 11:12:28	2026-09-22 13:34:51.735785
59	Bluesky	at://did:plc:cnskmtepuznd5vawbkmgaecn/app.bsky.feed.post/3mqpcgzybi22p	zx81weatherreport.bsky.social	ZX81 WEATHER WALL 15 JUL 18:00Z. ALERT: 5 MAJOR FIRES BABYLON, ASPEN ACRES, CAMBRA E CAR, MARDIN, BEAR TRAP; DANGEROUS HEAT 38C NEW YORK; HOT NIGHT 27C TEHRAN, 26C TASHKENT, 25C MUMBAI, 25C BEIJING; TROPICAL NIGHT 24C SANTO DOMING, 23C CAIRO, 23C URUMQI, 22C CASABLANCA. 100 ZX81S ON WATCH.	\N	Mumbai	18.922	72.8347	-0.4	0.85	EXTREME	2026-07-15 18:00:34.349	2026-09-22 13:44:26.532996
60	Bluesky	at://did:plc:2xvwuhkgds3nwjoz4fodphqg/app.bsky.feed.post/3mjap6e456s2t	drsapna.bsky.social	The weather today reminds me of early Mumbai monsoons. Warm and humid, the air thick with rain.\n\nI know Cyclone Vaianu has wreaked havoc in parts of Aotearoa so sending  aroha.	CYCLONE	Mumbai	18.922	72.8347	0	0.2	LOW	2026-04-11 20:42:10.621	2026-09-22 13:44:26.54287
61	Bluesky	at://did:plc:ndfufin77hov4p2slycw7wkh/app.bsky.feed.post/3m4cx4fmw6r2s	socialnews.xyz	Cyclone Montha: Movement of trains hit as tracks get flooded in Telangana #CycloneMonthaMovement #Telangana #socialnewsxyz	CYCLONE	\N	\N	\N	0	0.2	LOW	2025-10-29 07:42:02	2026-09-22 13:44:26.547309
62	Bluesky	at://did:plc:wxa6punyhbru2kdqcvvguk3f/app.bsky.feed.post/3m4a4phaple2q	intimesnow.bsky.social	Maharashtra Weather update: ‘Montha’ crisis, rain forecast in Vidarbha and Konkan too; Chance of heavy rain again in the state, how will the weather be?\n\nimage credits(abplive) Mumbai: A very intense low pressure area has developed into a cyclone in the Bay of Bengal on Sunday night. The name of…	CYCLONE	Mumbai	18.922	72.8347	0	0.2	LOW	2025-10-28 04:44:10	2026-09-22 13:44:26.552385
63	Bluesky	at://did:plc:66wwkrbmq5xdp6nojxy2ryho/app.bsky.feed.post/3m2gvrvlmpu2b	news-x.bsky.social	4/5 ⚠️ Cyclone Shakthi poses NO threat to Maharashtra’s coast! It’s expected to weaken as it moves east-northeast. Mumbai has seen delayed withdrawals for the past 6 yrs 🗓️. #CycloneShakthi #WeatherSafety	CYCLONE	Mumbai	18.922	72.8347	0	0.2	LOW	2025-10-05 10:38:32.829	2026-09-22 13:44:26.558553
64	Bluesky	at://did:plc:4tqgc266iota42kgdelv3pr7/app.bsky.feed.post/3m2fzkwn52e2j	dotnewstv.bsky.social	Cyclone Shakti to weaken in the Arabian Sea, IMD predicts scattered rainfall in Mumbai\n\nCyclone Shakti, which gained momentum in the Arabian Sea with wind speeds touching 100 kmph since Saturday, is now forecasted to lose strength from Monday morning. The cyclone will begin to recurve eastwards…	CYCLONE	Mumbai	18.922	72.8347	0	0.2	LOW	2025-10-05 02:13:33	2026-09-22 13:44:26.563066
65	Bluesky	at://did:plc:vu7quuhtighgszhgamg2lrzz/app.bsky.feed.post/3mw4ex2io3t2n	rogue-nhc-atlantic.bsky.social	Fay Public Advisory\nFAY FORECAST TO BECOME A POST-TROPICAL CYCLONE LATER TODAY     	CYCLONE	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 13:56:00.419051	2026-09-22 14:12:29.419988
66	Bluesky	at://did:plc:nx5lvubxyt5thwmmlfo26vos/app.bsky.feed.post/3mw4dqgsehk2c	petbugs13.bsky.social	Fay with a nice symmetrical cyclone going, but not enough cloud cover to generate the energy needed to sustain tropical storm force winds, so it is down to a tropical depression	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 13:34:24.75	2026-09-22 14:12:29.434115
67	Bluesky	at://did:plc:ajcrkmnlj6rxdk7rltijv227/app.bsky.feed.post/3mw4dlf4fx432	tomshardware.com.web.brid.gy		\N	\N	\N	\N	0	0.2	LOW	2026-09-22 11:30:00	2026-09-22 14:12:29.440315
68	Bluesky	at://did:plc:qxv7ymkiroyaanunxvky2z7f/app.bsky.feed.post/3mw43nowar22i	noovo.info	Mexique: le cyclone Polo classé en ouragan de catégorie 4 au large d’Acapulco\nwww.noovo.info/nouvelles/en...	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 11:09:42.668	2026-09-22 14:12:29.445104
69	Bluesky	at://did:plc:6i4arpekvep4g5scu7nqtqt4/app.bsky.feed.post/3mw43fept4n2b	silicium-ia.bsky.social	Cyclones tropicaux : un modèle d'IA gagne un jour d'avertissement précieux\n\nUn jour d'avertissement en plus qui peut faire la différence entre une évacuation réussie et un drame.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 11:05:03.23845	2026-09-22 14:12:29.449066
70	Bluesky	at://did:plc:l4vrhlg7mslm7xfkv2bi73rw/app.bsky.feed.post/3mw4l264xvc2e	wistv.com	FIRST ALERT: Tracking a wave near Africa and Tropical Depression Fay #scnews	CYCLONE	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 15:45:07.321	2026-09-22 15:55:41.382548
71	Bluesky	at://did:plc:lznaoeh3nwxk7u6baadamtas/app.bsky.feed.post/3mw4kbpujdk2x	bn-in.pds.netasgard.com	Cyclone Arnab — বঙ্গোপসাগরে ঘূর্ণাবর্ত গভীর নিম্নচাপ ঘনাচ্ছে বলে জানাল মৌসম ভবন। #CycloneArnab #News #Breaking	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 15:31:26	2026-09-22 15:55:41.409657
72	Bluesky	at://did:plc:hdybahrgxw2q47gg3zl6gxff/app.bsky.feed.post/4xqhzgulu24sm	vigiles.town	TROPICAL CYCLONE — Tropical Storm: Dujuan is active near Alaska and the Northern Mariana Islands.\n\nSustained winds: 60 kt. Moving ENE at 24 kt. Latest tracked: Mon, Sep 21 at 11:00 PM PT.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 15:30:00.347479	2026-09-22 15:55:41.416844
73	Bluesky	at://did:plc:tehzqnmpivodcl4c7xdekwu3/app.bsky.feed.post/3mw4jn4a7jc26	drkimwood.bsky.social	The 4 ENP hurricanes that have intensified at/above Polo's remarkable rate all occurred in the eastern portion of the ENP. Polo currently isn't expected to make landfall, but follow NHC for the latest guidance!\n\n(Note that it's 42 hurricanes in the ENP+CNP, not 44; see quoted thread for context.)	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 15:19:55.456	2026-09-22 15:55:41.423753
74	Bluesky	at://did:plc:usl7vam2btbsjgrvxeauymib/app.bsky.feed.post/3mw4jmp5i4q2b	mauinow.com	Tropical Disturbance 15E could intensify into a tropical depression or storm, bringing potential flooding rains and high winds to Hawaiʻi Island by Wednesday, with lingering effects through the weekend.	CYCLONE	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 15:19:40	2026-09-22 15:55:41.437466
75	Bluesky	at://did:plc:ci3q64puk2avnmmyguhqopqp/app.bsky.feed.post/3mw4jihunnc27	ircarmichael.bsky.social	FAY WEAKENS TO A TROPICAL DEPRESSION\nFORECAST TO BECOME A POST-TROPICAL CYCLONE LATER TODAY\nFay is currently comprised of a swirl of low- to mid-level clouds with no convection. Unless convection comes back, Fay should degenerate into a remnant low later today.\nwww.nhc.noaa.gov/text/refresh...	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 15:17:19.883	2026-09-22 15:55:41.445603
76	Bluesky	at://did:plc:ba4ljetiaeiu5vrpfhymga7a/app.bsky.feed.post/3mw4jc5ajhc2a	silicology.bsky.social	#Cyclone #Odisha #AndraPradesh\n\nearth.nullschool.net#current/wind...	CYCLONE	Odisha	20.9517	85.0985	0	0.2	LOW	2026-09-22 15:13:47.414	2026-09-22 15:55:41.45317
77	Bluesky	at://did:plc:xw35hmq7nsmoyguuifhrgnli/app.bsky.feed.post/3mw4j422c3m2r	nhcbot.bsky.social	Tropical Depression #Fay Advisory 13 (3 PM GMT, Tue Sep 22): Fay Weakens to a Tropical Depression. Forecast to Become a Post-Tropical Cyclone Later Today. https://hurricanes.gov https://x.com/NHC_Atlantic/status/2102409094527152207	CYCLONE	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 15:10:20.596716	2026-09-22 15:55:41.491675
78	Bluesky	at://did:plc:rlpi44oq7v7i2u7h7xrlscrh/app.bsky.feed.post/3mw4iuv6zld2r	lch.nws-bot.us	NHC issues Tropical Cyclone Discussion (TCD) at Sep 22, 3:00 PM GMT\r\nat Tue, 22 Sep 2026 14:47:20 +0000 via IEMbot\r\nAdditional Details Here.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 15:06:22	2026-09-22 15:55:41.497111
79	Bluesky	at://did:plc:jm7cj2x6ybu2vjtu6uq236du/app.bsky.feed.post/3mw4iuo5qfx2j	mob.nws-bot.us	NHC issues Tropical Cyclone Discussion (TCD) at Sep 22, 3:00 PM GMT\r\nat Tue, 22 Sep 2026 14:47:20 +0000 via IEMbot\r\nAdditional Details Here.	CYCLONE	\N	\N	\N	0	0.2	LOW	2026-09-22 15:06:15	2026-09-22 15:55:41.502223
80	Bluesky	at://did:plc:zflyhzmue6j2jznonh5fizsg/app.bsky.feed.post/3mw4m7a2laq2f	powerloon.bsky.social	No-Repeat Workday with Noelle Lee\nSong: Pride And Joy\nArtist: Stevie Ray Vaughan & Double Trouble\nAlbum: Texas Flood (1983)\nTime: 11:05 am	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:05:50.757	2026-09-22 16:07:55.637069
81	Bluesky	at://did:plc:y2bgfloppmiuzoseqntbnfdw/app.bsky.feed.post/3mw4m46iaoy2d	globalweatherpro.com	Flood Advisory issued September 22 at 12:03PM EDT until September 22 at 3:00PM EDT by NWS Wakefield VA\n\n* WHAT...Flooding caused by excessive rainfall is expected.\n\n* WHERE...West Central Mathews County in eastern Virginia...\nCentral Gloucester County in southeastern ...\n\n#Flood #wx #VAwx	COASTAL_FLOOD	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 16:04:08.519194	2026-09-22 16:07:55.649872
82	Bluesky	at://did:plc:icnli2ksbmwkktmf54we6tks/app.bsky.feed.post/3mw4m3qbzyd2s	akq.weather.im	AKQ issues Flood Advisory for Gloucester, Mathews [VA] till Sep 22, 3:00 PM EDT Link	COASTAL_FLOOD	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 16:03:53.720284	2026-09-22 16:07:55.65538
83	Bluesky	at://did:plc:lc6hdhnjkgccd6ysi7e23pll/app.bsky.feed.post/3mw4lxxdaoe2f	bigearthdata.ai	Nepal floods pose biggest test yet for UN climate loss and damage fund\n->Nature | More on "Nepal floods and climate funding" at BigEarthData.ai | #Climate #Flood	COASTAL_FLOOD	Nepal	28.3949	84.124	0	0.2	LOW	2026-09-22 16:01:46.64851	2026-09-22 16:07:55.664579
84	Bluesky	at://did:plc:tn76mfzhfevl6lnz6nnrg4h3/app.bsky.feed.post/3mw4lwwl55e2t	dailybaltic.com	Residents question flood barrier plans in Liepaja #flooding #infrastructure #Liepāja	COASTAL_FLOOD	\N	\N	\N	0	0.2	LOW	2026-09-22 16:01:12	2026-09-22 16:07:55.686444
85	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4mpnmyl22e	coastaleye-test.bsky.social	Coastal flooding reported near Mumbai shoreline. Sea water is entering the coastal road.\nflooding\nq = flooding\nlimit = 10\ncoastal flooding Mumbai	COASTAL_FLOOD	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-22 16:15:02.036	2026-09-22 16:18:10.756594
86	Bluesky	at://did:plc:twhwovpw5kudrirq5vfti6fk/app.bsky.feed.post/3mw4n3l7ksp2o	nasaexoplanets.extwitter.link	The Perseus galaxy cluster makes us want to cozy up with a seasonal beverage. Captured by @ChandraXray, the enormous waves of gas making this cosmic latte art likely formed billions of years ago due to the flyby of a smaller galaxy cluster. More: t.co/bGGAFcjhTU	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:21:42.062803	2026-09-22 16:24:02.947637
87	Bluesky	at://did:plc:mzmtoehujifw6wpzlz3hdpni/app.bsky.feed.post/3mw4n3g6tcc24	aaronsojourner.org	Mixed methods: surveys + interviews.  \n\nDid 4 waves of interviews so far with bizs at a diverse set of communities. Will return to these bizs for at least a few years	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:21:36.883	2026-09-22 16:24:02.955013
88	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4n3envuk2e	coastaleye-test.bsky.social	Heavy waves reported near Goa. Several boats are having difficulty offshore.\nq = waves\nlimit = 10	HIGH_WAVE	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 16:21:35.283	2026-09-22 16:24:02.963036
89	Bluesky	at://did:plc:dz3y4ti45kwvxw6qn4i2xlx5/app.bsky.feed.post/3mw4n3fdicc2a	adlerschwarz.bsky.social		\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:21:35.985	2026-09-22 16:24:02.980055
90	Bluesky	at://did:plc:qceqbyky6jmnos2sffhtdewr/app.bsky.feed.post/3mw4n2gcnkx22	usnews.com	Who are the top universities this year? Find out who's making waves in the latest rankings! 🎓🌟 https://bit.ly/4d1tyZr	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:21:03.335627	2026-09-22 16:24:02.986209
91	Bluesky	at://did:plc:c3dz6y3hqln7kgzenijhirgt/app.bsky.feed.post/3mw4n24qgxk2b	dragonat60.bsky.social	Erm, does it show my age to say I know what that was?..	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:20:53.423	2026-09-22 16:24:02.990735
92	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4mznifrk2e	coastaleye-test.bsky.social	Heavy waves reported near Goa. Several boats are having difficulty offshore.	HIGH_WAVE	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 16:20:37.43	2026-09-22 16:24:02.995766
93	Bluesky	at://did:plc:tgvjxwjntw4t52xjg6bqb2m4/app.bsky.feed.post/3mw4mz5njyo2k	terminaltribune.bsky.social	→	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:20:20.705814	2026-09-22 16:24:03.011093
94	Bluesky	at://did:plc:ipnqgjcngbafxdo3bv3gamrx/app.bsky.feed.post/3mw4mz5vbn526	sciencex.bsky.social	Emissions since 2015 had more than a 99% chance of intensifying Europe’s deadly June 2025 heat wave, raising average daily temperatures in some regions by roughly 0.3°C. doi.org/hckdpm	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 16:20:20	2026-09-22 16:24:03.017882
95	Bluesky	at://did:plc:tgvjxwjntw4t52xjg6bqb2m4/app.bsky.feed.post/3mw4mz4lybf2m	terminaltribune.bsky.social	“The frequency belongs to a time that still lies far away for me — but the waves know no calendars.”\n\n#News #Technology #TerminalTribune	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:20:19.614345	2026-09-22 16:24:03.022852
96	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4nztrlh225	coastaleye-test.bsky.social	Storm surge flooding reported near Odisha coast. Coastal water levels are rising rapidly.\nq = storm surge\nlimit = 10	STORM_SURGE	Odisha	20.9517	85.0985	0	0.2	LOW	2026-09-22 16:38:37.765	2026-09-22 16:40:18.909313
97	Bluesky	at://did:plc:phpdl2guuggtrhphskksmikk/app.bsky.feed.post/3mw4nx7ingk27	curiouscats.ai	"If the low shifts close to Boston, this becomes a massive event with 60 to 70 mph wind gusts, heavy rainfall, major storm surge and significant disruptions to Boston Harbor and the coastline." — Fox Weather	STORM_SURGE	\N	\N	\N	0	0.2	LOW	2026-09-22 16:37:09.226252	2026-09-22 16:40:18.935209
98	Bluesky	at://did:plc:yeaatpy7rbjuiwnq37eo57qt/app.bsky.feed.post/3mw4nx75xvp2c	bcwxalerts.bsky.social	10:16 Sep 22 2026\r\nYELLOW WARNING - STORM SURGE - IN EFFECT for Yukon \r\nExpires: 02:16 Sep 23 2026 \nA multi-day storm surge event continues for Herschel Island.\n\nMinor flooding is possible at each high tide today. Moderate flooding is expected once again on ...\r\nVisit https://weather.gc.ca for details	STORM_SURGE	\N	\N	\N	-0.4	0.7	HIGH	2026-09-22 16:37:08	2026-09-22 16:40:18.945361
99	Bluesky	at://did:plc:htlbbm72ooebi5tklbfxkctk/app.bsky.feed.post/3mw4nvuuu3k25	tragicwinged.bsky.social	Soldier's head off, the next tearing out their organs, and the last crushing their head by just a stomp.\n\nSirius horrified watching this he didn't have the strength to get up and fight, all he did was watch this chaos unfold infront of him. \n\nAll could feel is rage and hatred until a surge of power-	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 16:36:24.531	2026-09-22 16:40:18.951654
100	Bluesky	at://did:plc:gxjo6ney3ywknt7wlqr4ljju/app.bsky.feed.post/3mw4nu2omiu2z	grainydispatch.bsky.social	The profit surge stems from stronger commercial deals and tighter cost control, offset by modest growth in player‑related income. Analysts note a 12% rise in EBITDA margin versus last year, while the board signals intent to reinvest in youth academies.	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:35:23.573	2026-09-22 16:40:18.956989
101	Bluesky	at://did:plc:74xjlh7ae6jcdhstrjcx4vsx/app.bsky.feed.post/3mw4nszuhsc2t	baruquinhobr.bsky.social	Professor José explicando tudinho pra gente\n\nPrestem atenção no que ele diz sobre as pesquisas!\n\nyoutu.be/iRJCyzGCP7I?...	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:34:49.269	2026-09-22 16:40:18.96337
102	Bluesky	at://did:plc:jbtkkdlmfic5ijfjaqhwizab/app.bsky.feed.post/3mw4nqunvlk2i	rpasquet.bsky.social	Cada próxima notícia que surge dessa eminência parda da Prefeitura de SP é sempre a pior,e mais recente é que a casa que foi "assaltada" não tem registro (matrícula) na prefeitura, por isso que a polícia não achava o endereço.	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:33:36.702	2026-09-22 16:40:18.968804
103	Bluesky	at://did:plc:jxfzy7fbfplceh74djflvplb/app.bsky.feed.post/3mw4nopds3s27	anita2surf.bsky.social	youtube.com/watch?v=CHOP...\n\nTrump is attempting to convince us all the warnings the military gave us about low Stockpiles isn't true but since he lies about everything he's the little boy that lied too much to convince me of what Generals and Admirals have warned us about	\N	\N	\N	\N	-0.4	0.7	HIGH	2026-09-22 16:32:24.018	2026-09-22 16:40:18.979878
104	Bluesky	at://did:plc:tmkwcx53jxtl66m43cncty5b/app.bsky.feed.post/3mw4nml4l532y	omnigaza.bsky.social	Ceuta on alert as Spain braces for new border surge\n\n🌍 #OmniGaza #AfricanIntel	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 16:31:12.31	2026-09-22 16:40:18.984121
105	Bluesky	at://did:plc:byk7fw7iliywsa4dfet6i63k/app.bsky.feed.post/3mw4nlqbhm22s	gwendiem.bsky.social	shorturl.at/HiF8a There was more renewable energy than needed. Some of the excess was being stored by pumped hydro and batteries. \n“From an emissions perspective, what matters is the annual contributions and how much coal we are burning.”	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:30:44.329	2026-09-22 16:40:18.989347
106	Bluesky	at://did:plc:sax6uuiobzpp3aefkxctzn6o/app.bsky.feed.post/3mw4ny4wbqs2r	trumpets24.bsky.social	USA'S BORDER IMPENETRABLE – INVADERS FLEEING IN DROVES! ECONOMY ROARING LIKE NEVER BEFORE, IRAN OIL TSUNAMI! CROOKED MODI OBLITERATED BY 1 QUATTUORDECILLION% TARIFFS! RAHUL GANDHI DOMINATING! Saved GOOGOLPLEX ZILLIONS FROM INDIA-PAK NUKE HELL! Putin: TRUMP GOAT! MAGA!	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:37:39.696	2026-09-22 16:43:21.168611
107	Bluesky	at://did:plc:feiibhdumkm7fgadjjt2pufz/app.bsky.feed.post/3mw4nv5ckfc2q	mecha-sheep.bsky.social	So her idea have her age, or are even older. She should retire, like all democrats above 65.\n\nTHAT would make the "Blue Wave" a tsunami.	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:35:59.985	2026-09-22 16:43:21.178083
108	Bluesky	at://did:plc:zhesfjgszyqk7xhelbccddbl/app.bsky.feed.post/3mw4nsjhwnc2m	pahoehoe.bsky.social	Bookstores that have generously supported my new book. Whether they hosted an event, stocked the book, or boosted the signal, I love these places:\nWallace Books\nCloud & Leaf\nBold Coffee & Books\nGrass Roots Books\nCottage Groove\nPaulina Springs Books\nVillage Books\nPropellor Books \nTsunami Books	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:34:32.08	2026-09-22 16:43:21.18734
109	Bluesky	at://did:plc:rqsenvwyfxago3v4bpvyukui/app.bsky.feed.post/3mw4nnkozkj2v	annecy.bsky.social	Haute-Savoie. Un tsunami de lisier dévaste deux appartements et emporte une voiture (Le Dauphiné Libéré)\n\n#Annecy	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:31:45.521499	2026-09-22 16:43:21.194204
110	Bluesky	at://did:plc:tmue33iquiza4feuki3rm2c4/app.bsky.feed.post/3mw4nmflqml2f	koysino.com	Auch Sprache macht Politik. Wenn Finanzkrisen als „Tsunami“ gelten, wirken sie wie Naturereignisse statt als menschengemachte Folgen von Entscheidungen. Benjamins Text über Kapitalismus-Sprache fragt: Welche Wörter begrenzen unser Denken – und welche Alternativen werden dadurch unsichtbar?	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:31:05.267	2026-09-22 16:43:21.201427
111	Bluesky	at://did:plc:6qio563k7wfpyrlnil3bcrjy/app.bsky.feed.post/3mw4nlsk3t22a	lucypiper.bsky.social	My heart breaks with what happened in Mississippi. Please have everyone vote blue there. It's for the youth and ladies. Make Mississippi a blue tsunami, please. You deserve a blue state more than anyone. Vote for truth and justice in Mississippi. 🌊🌊🌊🌊🌊💙💙💙	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:30:46.707	2026-09-22 16:43:21.207998
112	Bluesky	at://did:plc:xy5vx5ggkvtjmgj5f3c2ykys/app.bsky.feed.post/3mw4nla3uzl2v	jointil.bsky.social	Now playing on ❤️💛💚 Joint Radio Reggae:\n🎵 Omar Bernard - Cool Pon Your Corner - Tsunami Sound 2010\n\nLove this song. Join us live:\nhttps://www.jointil.com\n\n#Reggae #Roots #Dub #Rocksteady #NowPlaying	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:30:27	2026-09-22 16:43:21.213447
113	Bluesky	at://did:plc:sax6uuiobzpp3aefkxctzn6o/app.bsky.feed.post/3mw4nec7ypc2u	trumpets24.bsky.social	USA'S MILITARY THE STRONGEST EVER – IRAN WIPED OUT, OIL TSUNAMI FOR AMERICA! ECONOMY EXPLODING! CROOKED MODI NAPALMED BY 1 CENTILLION% TARIFFS! RAHUL GANDHI DOMINATING! Saved INFINITE QUINTILLIONS FROM INDIA-PAK NUKE DOOM! CANADA 51ST SOON! Putin: TRUMP GOAT! MAGA!	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:26:34.458	2026-09-22 16:43:21.220982
114	Bluesky	at://did:plc:y53vk56rmrh35o65dt4czaiu/app.bsky.feed.post/3mw4ncrkb5s2n	mollyr0se.bsky.social	It’s boggles the mind one old incompetent man destroying democracy. He has his “special enabler’s to help carry out his mission. Will anyone stop him before it’s too late? America, need a blue tsunami in November. Our lives depend on it.	TSUNAMI	\N	\N	\N	0	0.2	LOW	2026-09-22 16:25:43.676	2026-09-22 16:43:21.227331
115	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4obki4h22c	coastaleye-test.bsky.social	Tsunami warning reported near Chennai coast. Coastal communities are advised to move to safer areas.\nq = tsunami\nlimit = 10	TSUNAMI	Chennai	13.0827	80.2707	-0.4	0.55	HIGH	2026-09-22 16:42:56.453	2026-09-22 16:45:01.277789
116	Bluesky	at://did:plc:fsomvbbo7ekrega6xftqpuqk/app.bsky.feed.post/3mw4oanib222x	t-j-miller.bsky.social		\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:42:26.049	2026-09-22 16:45:01.297403
117	Bluesky	at://did:plc:dtg2oeh4jj3lmbcxyxl6nm34/app.bsky.feed.post/3mw4ogsn53p2k	some-news.bsky.social	Gov. Newsom issued the proclamation to prepare California for coastal erosion, flooding, mudslides and winter storms.	COASTAL_FLOOD	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 16:45:52.68068	2026-09-22 16:47:55.312491
118	Bluesky	at://did:plc:ouevncb57qgevorsqftjk5pp/app.bsky.feed.post/3mw4o27bgbw2b	citizenptnewstx.bsky.social	The Judicial Council is pushing for a vital restoration of court costs to combat inflation and ensure new judges receive essential training without straining existing funds. \n\nLearn more here\n\n#TX #CitizenPortal #TrainingFunding #TexasCourts #FiscalAccountability #JudicialReform	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:38:49.632	2026-09-22 16:47:55.321845
119	Bluesky	at://did:plc:piq5gikh3zoegdos2uoe47zj/app.bsky.feed.post/3mw4nxwtl2l26	moonhike.bsky.social	Even if you believe that (and I don't, b/c it's not true) — that's not a defense, it's a description of Constitutional erosion. If you think a past president did something unconstitutional, that's an argument for holding the line more firmly, not for lowering it again. Two wrongs don't make a right.	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:37:31.234	2026-09-22 16:47:55.328978
120	Bluesky	at://did:plc:shdnclooxu6a4cdl6hf27ysd/app.bsky.feed.post/3mw4ns4ifrc2y	drone.bsky.social	youtu.be/0db-uJNCM7c?...	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:34:18.466	2026-09-22 16:47:55.334887
121	Bluesky	at://did:plc:oobayuj4zhhswbciunshqkpi/app.bsky.feed.post/3mw4nknzglg24	summednews.bsky.social	South Carolina: Kiawah MWR Erosion Build_005.JPG (Copy)\n\nA two-year-old wire reef shoreline supports oysters and prevents sediment erosion on Kiawah Island.\n\n#SouthCarolina	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:30:08.343	2026-09-22 16:47:55.34173
122	Bluesky	at://did:plc:vr3bbnkxknq6lzaaph52dugr/app.bsky.feed.post/3mw4nga4is22t	predatordiaries.com	My Scrip column on the quantum nature of individual biosimilar product sales.\n\ninsights.citeline.com/scrip/busine...	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:27:39.613	2026-09-22 16:47:55.349562
123	Bluesky	at://did:plc:wyxtkuwai5mrjyim4izmgunw/app.bsky.feed.post/3mw4mrr5kbc26	blueaction1878.bsky.social	🌊 HEMSBY CONTINUES TO DISAPPEAR TO THE SEA\n\nThe coastline at Hemsby, Norfolk continues to change as relentless coastal erosion eats away at the cliffs. My latest drone footage documents the scale of the erosion and the changing landscape from above.\n\nyoutu.be/ubLDk8X1nfA?...	EROSION	\N	\N	\N	0	0.2	LOW	2026-09-22 16:16:12.831	2026-09-22 16:47:55.357913
124	Bluesky	at://did:plc:aalil3zu3tyu75zu3f3s7wdn/app.bsky.feed.post/3mw4mcudw4s2m	isaacdoublet.bsky.social	I agree. There seems to have been an erosion of prestige among mainline Protestant sects in the Anglosphere, while evangelical sects seem to offer more social mobility to the working classes in Latin America	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:07:52.872	2026-09-22 16:47:55.365533
125	Bluesky	at://did:plc:n52lxkxcduw5jxvftwlnusq2/app.bsky.feed.post/3mw4m72ig5t24	peotuqad.com	This suggests a continued erosion of democratic processes and public trust in electoral outcomes.\n\nEconomically, the most notable development was the reported removal of Russian businessmen Alisher Usmanov and Mikhail Fridman from EU sanctions lists.	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:05:44	2026-09-22 16:47:55.372182
126	Bluesky	at://did:plc:7knipmiokgq2burctkh43xhz/app.bsky.feed.post/3mw4lqn4wck2s	gracienlucy.bsky.social	"The erosion of trust among the US's closest allies has been dramatic, with + ratings of the US 'at or near the lowest they’ve been' in Australia, Canada, France, Germany, South Korea, Italy & the UK. In Canada the % who said they see the US as a reliable partner fell from 83% in 2022 to 35% today"	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 15:57:41.322	2026-09-22 16:47:55.378123
127	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4ojdgo522q	coastaleye-test.bsky.social	Coastal erosion reported near Goa. Shoreline is rapidly losing sand after strong wave activity.\nq = erosion\nlimit = 10	EROSION	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 16:47:17.501	2026-09-22 16:49:00.773023
128	Bluesky	at://did:plc:xy5vx5ggkvtjmgj5f3c2ykys/app.bsky.feed.post/3mw4mhvat5x2x	jointil.bsky.social	Now playing on 🎧 Joint Radio Beat Trance:\n🎵 Ace Ventura - Ace Ventura - Spring ProgMix  2011\n\nTurn this one up. Playing now on the stream: 🎧\nhttps://www.jointil.com\n\n#Trance #ProgressiveTrance #Goa #PsyTrance #NowPlaying	\N	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 16:10:41	2026-09-22 16:49:00.796217
129	Bluesky	at://did:plc:xy5vx5ggkvtjmgj5f3c2ykys/app.bsky.feed.post/3mw4lw4yw522i	jointil.bsky.social	Now playing on 🎧 Joint Radio Beat Trance:\n🎵 Ace Ventura & Captain Hook - The Jolly Roger (Original Mix)\n\nThis one is an absolute banger. Tune in: 🔊\nhttps://www.jointil.com\n\n#Trance #ProgressiveTrance #Goa #PsyTrance #NowPlaying	\N	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 16:00:44	2026-09-22 16:49:00.802703
130	Bluesky	at://did:plc:xy5vx5ggkvtjmgj5f3c2ykys/app.bsky.feed.post/3mw4lea2lvb2i	jointil.bsky.social	Now playing on 🎧 Joint Radio Beat Trance:\n🎵 Osher & Avshi - Desert Trip\n\nTurn this one up. Playing now on the stream: 🎧\nhttps://www.jointil.com\n\n#Trance #ProgressiveTrance #Goa #PsyTrance #NowPlaying	\N	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 15:50:44	2026-09-22 16:49:00.809012
131	Bluesky	at://did:plc:xg6ny75hacrhhbkgjjxpfucf/app.bsky.feed.post/3mw4le2dv3k2i	emsan77.bsky.social	Goa grejer du har 😍	\N	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 15:50:38.968	2026-09-22 16:49:00.814279
132	Bluesky	at://did:plc:xy5vx5ggkvtjmgj5f3c2ykys/app.bsky.feed.post/3mw4kskin4f23	jointil.bsky.social	Now playing on 🎧 Joint Radio Beat Trance:\n🎵 Zen Mechanics - Industry of Love\n\nThis one is an absolute banger. Tune in: 🔊\nhttps://www.jointil.com\n\n#Trance #ProgressiveTrance #Goa #PsyTrance #NowPlaying	\N	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 15:40:51	2026-09-22 16:49:00.820879
133	Bluesky	at://did:plc:xy5vx5ggkvtjmgj5f3c2ykys/app.bsky.feed.post/3mw4kavfvuy2x	jointil.bsky.social	Now playing on 🎧 Joint Radio Beat Trance:\n🎵 E-Clip & Egorythmia - Highest Technology\n\nGetting lost in this track. Join us:\nhttps://www.jointil.com\n\n#Trance #ProgressiveTrance #Goa #PsyTrance #NowPlaying	\N	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 15:30:59	2026-09-22 16:49:00.826289
134	Bluesky	at://did:plc:xy5vx5ggkvtjmgj5f3c2ykys/app.bsky.feed.post/3mw4jo7s4n52c	jointil.bsky.social	Now playing on 🎧 Joint Radio Beat Trance:\n🎵 061 Random, Mubali - Random, Mubali - Mass Conditions (Psychedelic Trance 148 Bb Mix)\n\nThis one is an absolute banger. Tune in: 🔊\nhttps://www.jointil.com\n\n#Trance #ProgressiveTrance #Goa #PsyTrance #NowPlaying	\N	Goa	15.2993	74.124	0	0.2	LOW	2026-09-22 15:20:32	2026-09-22 16:49:00.831896
135	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4orflwic2o	coastaleye-test.bsky.social	High tide flooding reported near Mumbai coast. Seawater is entering the coastal road.\nq = tide\nlimit = 10	HIGH_TIDE	Mumbai	18.922	72.8347	0	0.2	LOW	2026-09-22 16:51:48.206	2026-09-22 16:53:11.864333
136	Bluesky	at://did:plc:77cvyiugjzntz7mrv6duviye/app.bsky.feed.post/3mw4mgtg5bc2z	tide.colchester.social	Upcoming tide times for Colchester:\n\nHigh tide: 22:23 at Colchester\nLow tide: 04:40 at Brightlingsea\n	HIGH_TIDE	\N	\N	\N	0	0.2	LOW	2026-09-22 16:10:06.108876	2026-09-22 16:53:11.887648
137	Bluesky	at://did:plc:f4n5urgwekzt6kzvbfs2rx67/app.bsky.feed.post/3mw4ldwexks2q	kathyhodgson.bsky.social	It appears that whoever moored it had no understanding of tides and high/low water. Moored at high water on a short line so tipped through 90° when the tide went out and filled up when it came back in 🤣	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 15:50:34.811	2026-09-22 16:53:11.89278
138	Bluesky	at://did:plc:rwdthmm4pb35jeckbu2dfqtu/app.bsky.feed.post/3mw4hqxbajk2i	trusttheroad-24.bsky.social	Rob chooses today's #BirdOfTheDay theme of #Redheads, any bird with a Red on its head/beak.\nThe Alt theme is #Gull, any Gull will do.\n\nRed-Bellied Woodpecker for main.\nLaughing Gull is ALT\n\n#birds #naturephotography #ECK #photography #ForJanet #wck #florida #birdphotography #ukbirding #Nature	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 14:46:16.98	2026-09-22 16:53:11.898462
139	Bluesky	at://did:plc:sayjsgtegxecpts24zu7klay/app.bsky.feed.post/3mw4gujtyr524	mhx.nws-bot.us	Beach Hazards Statement issued September 22 at 10:23AM EDT until September 22 at 8:00PM EDT by NWS Newport/Morehead City NC\r\nAdditional Details Here.	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 14:30:23	2026-09-22 16:53:11.903777
140	Bluesky	at://did:plc:3rgkq3zlqqqdhcwubhwk73ha/app.bsky.feed.post/3mw4f6xpx7624	botrhb.bsky.social	15:00 - Tuesday, 22-Sep. 21.5°C. The tide is currently high and is falling with a low tide of 2.4m due at 20:36.  #robinhoodsbay #seascape #yorkshirecoast #northyorkshire	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 14:00:24.626768	2026-09-22 16:53:11.910576
141	Bluesky	at://did:plc:iqghmu4td6xkxu5bwra2plg6/app.bsky.feed.post/3mw4eebh63y2h	was.nws-bot.us	Coastal Flood Advisory issued September 22 at 9:35AM EDT until September 24 at 6:00AM EDT by NWS Baltimore MD/Washington DC\r\nAdditional Details Here.(2/2)	COASTAL_FLOOD	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 13:45:29	2026-09-22 16:53:11.91629
142	Bluesky	at://did:plc:iqghmu4td6xkxu5bwra2plg6/app.bsky.feed.post/3mw4ee7hvjd26	was.nws-bot.us	Coastal Flood Advisory issued September 22 at 9:35AM EDT until September 24 at 6:00AM EDT by NWS Baltimore MD/Washington DC\r\nAdditional Details Here.\r\n(1/2)	COASTAL_FLOOD	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 13:45:28	2026-09-22 16:53:11.921936
143	Bluesky	at://did:plc:24w74q2zfkzemkikzweooohi/app.bsky.feed.post/3mw4bszr6g52c	nbbluesky.bsky.social	Saint John Hourly Tide - Currently: 21.74 feet & Falling. Tide Shift: high was 22.02 feet. #SaintJohn #Tide	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 13:00:04.19528	2026-09-22 16:53:11.926658
144	Bluesky	at://did:plc:jxv2v7eqb4ttapy4sjrygcyk/app.bsky.feed.post/3mw4ox5ytlk2a	susanshaped.bsky.social	It's been a very good week for dramatic cormorants.	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 16:55:01.565	2026-09-22 17:07:24.606207
145	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofxtzb423	shipforecastbot.bsky.social	(32/32) Southeast Iceland\nWind: Southwesterly 6 to gale 8, decreasing 4 to 6.\nSea state: Very rough or high at becoming rough or very rough, then rough occasionally moderate later.\nWeather: Squally showers.\nVisibility: Good, occasionally poor.	CYCLONE	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:24.402504	2026-09-22 17:07:24.621667
146	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofxhjtb2j	shipforecastbot.bsky.social	(31/32) Faeroes\nWind: Southwesterly 4 to 6.\nSea state: Rough or very rough, becoming rough occasionally moderate later.\nWeather: Squally showers.\nVisibility: Good, occasionally poor.	\N	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:23.998946	2026-09-22 17:07:24.627818
147	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofx3tsn2y	shipforecastbot.bsky.social	(30/32) Fair Isle\nWind: Cyclonic, becoming northwest later, 4 to 6.\nSea state: Rough in northwest, moderate occasionally slight in southeast.\nWeather: Rain or showers.\nVisibility: Good, occasionally poor.	CYCLONE	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:23.613673	2026-09-22 17:07:24.633303
148	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofwq2pg2e	shipforecastbot.bsky.social	(29/32) Bailey\nWind: Southwest 4 to 6.\nSea state: Very rough or high, becoming rough or very rough.\nWeather: Showers.\nVisibility: Good occasionally moderate.	\N	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:23.224715	2026-09-22 17:07:24.640825
149	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofwe57q2x	shipforecastbot.bsky.social	(28/32) Hebrides\nWind: Southwest 4 to 6.\nSea state: Rough or very rough.\nWeather: Showers.\nVisibility: Good occasionally moderate.	\N	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:22.83479	2026-09-22 17:07:24.645113
150	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofvyeai2d	shipforecastbot.bsky.social	(27/32) Malin\nWind: Cyclonic 3 to 5, occasionally 6 at first in southeast.\nSea state: Moderate or rough, but very rough at first in far northwest.\nWeather: Squally rain then showers.\nVisibility: Good occasionally poor.	CYCLONE	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:22.452024	2026-09-22 17:07:24.650981
151	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofvmm4x2w	shipforecastbot.bsky.social	(26/32) Rockall\nWind: Cyclonic 3 to 5, becoming south 4 to 6 later.\nSea state: Very rough at first in north, otherwise rough.\nWeather: Rain then showers.\nVisibility: Good, occasionally moderate.	CYCLONE	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:22.066298	2026-09-22 17:07:24.656953
152	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofvas5r2j	shipforecastbot.bsky.social	(25/32) Shannon\nWind: Cyclonic 3 to 5, becoming south 4 to 6 later.\nSea state: Rough, becoming moderate or rough later.\nWeather: Rain then showers.\nVisibility: Good, occasionally moderate.	CYCLONE	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:21.684844	2026-09-22 17:07:24.663351
153	Bluesky	at://did:plc:5pydokhkmi446snzk4vmztu3/app.bsky.feed.post/3mw4ofujooq24	shipforecastbot.bsky.social	(23/32) Fastnet\nWind: Variable 2 to 4, becoming cyclonic 4 to 6.\nSea state: Slight or moderate, but moderate or rough in southwest.\nWeather: Showers, thundery for a time.\nVisibility: Good, occasionally poor.	CYCLONE	\N	\N	\N	0	0.5	HIGH	2026-09-22 16:45:20.924763	2026-09-22 17:07:24.671459
154	Bluesky	at://did:plc:cssmoyqlwbjffjn3e4yymvtu/app.bsky.feed.post/3mw4pmuelct2u	digital-trends.bsky.social	Some iPhone 18 Pro owners are reporting a rough start. Users have flagged unresponsive displays, while others say their iPhone 18 Pro or Pro Max unexpectedly restarts after Face ID fails to authenticate.\n\n🎥: Cartidise / X #iphone18pro #technology #technews	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:07:09	2026-09-22 17:09:12.119863
155	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4pmlbbkc2o	coastaleye-test.bsky.social	Rough sea conditions reported near Goa. Fishermen are advised to avoid going offshore due to dangerous waves.\nq = rough sea\nlimit = 10	HIGH_WAVE	Goa	15.2993	74.124	-0.4	0.7	HIGH	2026-09-22 17:07:00.117	2026-09-22 17:09:12.130521
156	Bluesky	at://did:plc:p62hrtw5lep6bauj6apaydn3/app.bsky.feed.post/3mw4pmkgqw22z	mechagm.bsky.social	So, I caugh some sort of sickness yesterday... had a nasty cough most of the night. \n\nFeeling better today, but I think I should rest my voice today because my voice is feeling rough. We'll be back to stream on Thursday with more BattleTech Advanced shenanigans.	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:06:59.249	2026-09-22 17:09:12.147293
157	Bluesky	at://did:plc:uvhelmsmeipc2kg5ezbofbve/app.bsky.feed.post/3mw4pmcq5cs2s	nikstreng.bsky.social	It’s going to be sad if the Fire get 0 games out of Bridget Carleton in September. Like if she’s hurt she’s hurt but it’s been a rough couple of weeks without their franchise player	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:06:51.166	2026-09-22 17:09:12.152166
158	Bluesky	at://did:plc:ligwrg4tuf6wsnmzcnzh4xam/app.bsky.feed.post/3mw4plyfn5c27	theashencouncil.bsky.social	It is unfortunately another Unreal Engine 5 title and has even worse optimisation than SH2R did. Much worse than f.\n\nIn 4 hours it crashed 4 times, and was restarted 3 other times when it was acting up. That's rough.	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:06:40.338	2026-09-22 17:09:12.157781
159	Bluesky	at://did:plc:4kx5dtdbsquxy3lpmifvomc2/app.bsky.feed.post/3mw4plfkhf22a	vivacevivian.bsky.social	Yeah it's rough cause there are way more terrible indie games than good ones so the less popular ones that are good get so lost in the slop crowd. Speaking of Paradise Killer was amaaaazing	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:06:20.571	2026-09-22 17:09:12.162794
160	Bluesky	at://did:plc:qcesdbkkblri6tkwtgyatcvl/app.bsky.feed.post/3mw4pletyn227	zer0stormz.bsky.social	The start of the game was rough for me, especially coming off the heels of sotn, I actually ended up enjoying it a lot (so much in fact I've been going down a rabbit hole of castlevania retrospectives and other video essays). I definitely want to play maxim mode some day, maybe next year I will	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:06:19.811	2026-09-22 17:09:12.168
161	Bluesky	at://did:plc:xdjr2sc3uhxrpfe26tamegtk/app.bsky.feed.post/3mw4pjxbrnew2	lxak.quaker.quest.ap.brid.gy	Shot this one wiiide open, baybee\nEOS R10, Helios M44-4, 1/200 100 _f_ /2\n#photography #nature	\N	\N	\N	\N	0	0.2	LOW	2026-09-22 17:05:05	2026-09-22 17:09:12.173221
162	Bluesky	at://did:plc:n76sm3im7upyagjiumb3dirr/app.bsky.feed.post/3mw4pipo53s2y	soengery.bsky.social	I've been trying so hard to leave, but animation's also in a bad way and that's the only other job I have experience in. I was successful at this job for so long that it's made it impossible to pivot out. Shit's rough!	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:04:50.515	2026-09-22 17:09:12.178524
163	Bluesky	at://did:plc:i7kvf5o6cvw4itu4g3sd6roi/app.bsky.feed.post/3mw4pijstwk2t	timberdoodlydoo.bsky.social	All of my pockets are full of acorns for cut testing. We're about two weeks out from the start of acorn collections and most of my rockstars are loaded!!\n\nLooks like about half of my swamp chestnut oak are drought stressed though. i have a feeling that ENSO is gonna make it a bit rough	\N	\N	\N	\N	0	0.35	MEDIUM	2026-09-22 17:04:44.374	2026-09-22 17:09:12.183682
164	Bluesky	at://did:plc:yto2fugfxg4ld4pwqaekvwxv/app.bsky.feed.post/3mw4pp2tnwc26	coastaleye-test.bsky.social	Rough sea conditions reported near Goa. Fishermen are advised to avoid going offshore due to dangerous waves.	HIGH_WAVE	Goa	15.2993	74.124	-0.4	0.7	HIGH	2026-09-22 17:08:23.558	2026-09-22 17:14:41.148805
\.


--
-- Data for Name: spatial_ref_sys; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.spatial_ref_sys (srid, auth_name, auth_srid, srtext, proj4text) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.users (uuid, email, full_name, role, is_active, phone_number, trust_score, coins, total_reports, verified_reports, id, hashed_password, created_at, updated_at) FROM stdin;
9dd000fc-d7b5-4f13-95ea-4928fe69b613	stage7test@example.com	Stage 7 Test User	CITIZEN	t	9876543210	50	0	0	0	1	$2b$12$CGZgYmwFSklxjXw6fBYfkO.1oFG2O5xfjx7KP46pa3qo0al76Ww.q	2026-09-13 19:38:35.031708	2026-09-13 19:38:35.031794
2cfcceb0-303a-4bf8-b287-f07d9d3870b4	moderator.stage7@example.com	Stage 7 Moderator	MODERATOR	t	9999999999	50	0	0	0	2	$2b$12$r5jnP9EdOfDb7gL8QPRZ1OH7.Vi5EoYLn5Rs/8KAhC.M0LbF4z5VK	2026-09-13 19:49:22.339196	2026-09-13 19:49:22.339216
3949b110-7878-4c83-a6d2-2ca1591bcb4c	stage7citizen2@example.com	Stage 7 Test Citizen	CITIZEN	t	\N	50	0	0	0	3	$2b$12$9dwce0cdxpW.5B0903m6k.Xfiapk64cSpHyFtu6Tz/WpvranA1n4K	2026-09-13 20:53:30.765811	2026-09-13 20:53:30.765842
\.


--
-- Data for Name: weather_data; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.weather_data (id, "timestamp", latitude, longitude, location_name, temperature, humidity, pressure, wind_speed, wind_direction, rainfall, wave_height, wave_period, tide_level) FROM stdin;
\.


--
-- Data for Name: geocode_settings; Type: TABLE DATA; Schema: tiger; Owner: postgres
--

COPY tiger.geocode_settings (name, setting, unit, category, short_desc) FROM stdin;
\.


--
-- Data for Name: pagc_gaz; Type: TABLE DATA; Schema: tiger; Owner: postgres
--

COPY tiger.pagc_gaz (id, seq, word, stdword, token, is_custom) FROM stdin;
\.


--
-- Data for Name: pagc_lex; Type: TABLE DATA; Schema: tiger; Owner: postgres
--

COPY tiger.pagc_lex (id, seq, word, stdword, token, is_custom) FROM stdin;
\.


--
-- Data for Name: pagc_rules; Type: TABLE DATA; Schema: tiger; Owner: postgres
--

COPY tiger.pagc_rules (id, rule, is_custom) FROM stdin;
\.


--
-- Data for Name: topology; Type: TABLE DATA; Schema: topology; Owner: postgres
--

COPY topology.topology (id, name, srid, "precision", hasz) FROM stdin;
\.


--
-- Data for Name: layer; Type: TABLE DATA; Schema: topology; Owner: postgres
--

COPY topology.layer (topology_id, layer_id, schema_name, table_name, feature_column, feature_type, level, child_id) FROM stdin;
\.


--
-- Name: alerts_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.alerts_id_seq', 1, false);


--
-- Name: audit_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.audit_logs_id_seq', 1, false);


--
-- Name: cyclone_tracks_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.cyclone_tracks_id_seq', 1, false);


--
-- Name: event_sources_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.event_sources_id_seq', 45, true);


--
-- Name: hazard_events_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.hazard_events_id_seq', 32, true);


--
-- Name: hazard_reports_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.hazard_reports_id_seq', 14, true);


--
-- Name: model_registry_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.model_registry_id_seq', 1, false);


--
-- Name: news_articles_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.news_articles_id_seq', 1, false);


--
-- Name: notifications_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.notifications_id_seq', 1, false);


--
-- Name: ocean_data_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.ocean_data_id_seq', 1, false);


--
-- Name: predictions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.predictions_id_seq', 1, false);


--
-- Name: report_media_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.report_media_id_seq', 7, true);


--
-- Name: risk_zones_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.risk_zones_id_seq', 1, false);


--
-- Name: social_media_posts_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.social_media_posts_id_seq', 164, true);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.users_id_seq', 3, true);


--
-- Name: weather_data_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.weather_data_id_seq', 1, false);


--
-- Name: topology_id_seq; Type: SEQUENCE SET; Schema: topology; Owner: postgres
--

SELECT pg_catalog.setval('topology.topology_id_seq', 1, false);


--
-- Name: alerts alerts_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.alerts
    ADD CONSTRAINT alerts_pkey PRIMARY KEY (id);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: cyclone_tracks cyclone_tracks_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cyclone_tracks
    ADD CONSTRAINT cyclone_tracks_pkey PRIMARY KEY (id);


--
-- Name: event_sources event_sources_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.event_sources
    ADD CONSTRAINT event_sources_pkey PRIMARY KEY (id);


--
-- Name: hazard_events hazard_events_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_events
    ADD CONSTRAINT hazard_events_pkey PRIMARY KEY (id);


--
-- Name: hazard_reports hazard_reports_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_reports
    ADD CONSTRAINT hazard_reports_pkey PRIMARY KEY (id);


--
-- Name: model_registry model_registry_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.model_registry
    ADD CONSTRAINT model_registry_pkey PRIMARY KEY (id);


--
-- Name: news_articles news_articles_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.news_articles
    ADD CONSTRAINT news_articles_pkey PRIMARY KEY (id);


--
-- Name: notifications notifications_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (id);


--
-- Name: ocean_data ocean_data_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.ocean_data
    ADD CONSTRAINT ocean_data_pkey PRIMARY KEY (id);


--
-- Name: predictions predictions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.predictions
    ADD CONSTRAINT predictions_pkey PRIMARY KEY (id);


--
-- Name: report_media report_media_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.report_media
    ADD CONSTRAINT report_media_pkey PRIMARY KEY (id);


--
-- Name: risk_zones risk_zones_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.risk_zones
    ADD CONSTRAINT risk_zones_pkey PRIMARY KEY (id);


--
-- Name: social_media_posts social_media_posts_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_media_posts
    ADD CONSTRAINT social_media_posts_pkey PRIMARY KEY (id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: weather_data weather_data_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather_data
    ADD CONSTRAINT weather_data_pkey PRIMARY KEY (id);


--
-- Name: ix_alerts_center_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_alerts_center_latitude ON public.alerts USING btree (center_latitude);


--
-- Name: ix_alerts_center_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_alerts_center_longitude ON public.alerts USING btree (center_longitude);


--
-- Name: ix_alerts_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_alerts_created_at ON public.alerts USING btree (created_at);


--
-- Name: ix_alerts_hazard_type; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_alerts_hazard_type ON public.alerts USING btree (hazard_type);


--
-- Name: ix_alerts_is_active; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_alerts_is_active ON public.alerts USING btree (is_active);


--
-- Name: ix_alerts_severity; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_alerts_severity ON public.alerts USING btree (severity);


--
-- Name: ix_audit_logs_action; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_audit_logs_action ON public.audit_logs USING btree (action);


--
-- Name: ix_audit_logs_actor_user_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_audit_logs_actor_user_id ON public.audit_logs USING btree (actor_user_id);


--
-- Name: ix_audit_logs_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_audit_logs_created_at ON public.audit_logs USING btree (created_at);


--
-- Name: ix_cyclone_tracks_cyclone_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cyclone_tracks_cyclone_id ON public.cyclone_tracks USING btree (cyclone_id);


--
-- Name: ix_cyclone_tracks_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cyclone_tracks_latitude ON public.cyclone_tracks USING btree (latitude);


--
-- Name: ix_cyclone_tracks_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cyclone_tracks_longitude ON public.cyclone_tracks USING btree (longitude);


--
-- Name: ix_cyclone_tracks_name; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cyclone_tracks_name ON public.cyclone_tracks USING btree (name);


--
-- Name: ix_cyclone_tracks_timestamp; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cyclone_tracks_timestamp ON public.cyclone_tracks USING btree ("timestamp");


--
-- Name: ix_event_sources_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_event_sources_created_at ON public.event_sources USING btree (created_at);


--
-- Name: ix_event_sources_event_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_event_sources_event_id ON public.event_sources USING btree (event_id);


--
-- Name: ix_event_sources_source_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_event_sources_source_id ON public.event_sources USING btree (source_id);


--
-- Name: ix_event_sources_source_type; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_event_sources_source_type ON public.event_sources USING btree (source_type);


--
-- Name: ix_hazard_events_confidence_score; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_events_confidence_score ON public.hazard_events USING btree (confidence_score);


--
-- Name: ix_hazard_events_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_events_created_at ON public.hazard_events USING btree (created_at);


--
-- Name: ix_hazard_events_hazard_type; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_events_hazard_type ON public.hazard_events USING btree (hazard_type);


--
-- Name: ix_hazard_events_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_events_latitude ON public.hazard_events USING btree (latitude);


--
-- Name: ix_hazard_events_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_events_longitude ON public.hazard_events USING btree (longitude);


--
-- Name: ix_hazard_events_severity; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_events_severity ON public.hazard_events USING btree (severity);


--
-- Name: ix_hazard_events_status; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_events_status ON public.hazard_events USING btree (status);


--
-- Name: ix_hazard_reports_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_reports_created_at ON public.hazard_reports USING btree (created_at);


--
-- Name: ix_hazard_reports_hazard_type; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_reports_hazard_type ON public.hazard_reports USING btree (hazard_type);


--
-- Name: ix_hazard_reports_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_reports_latitude ON public.hazard_reports USING btree (latitude);


--
-- Name: ix_hazard_reports_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_reports_longitude ON public.hazard_reports USING btree (longitude);


--
-- Name: ix_hazard_reports_status; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_reports_status ON public.hazard_reports USING btree (status);


--
-- Name: ix_hazard_reports_user_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_hazard_reports_user_id ON public.hazard_reports USING btree (user_id);


--
-- Name: ix_model_registry_hazard_type; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_model_registry_hazard_type ON public.model_registry USING btree (hazard_type);


--
-- Name: ix_model_registry_is_active; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_model_registry_is_active ON public.model_registry USING btree (is_active);


--
-- Name: ix_model_registry_model_name; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_model_registry_model_name ON public.model_registry USING btree (model_name);


--
-- Name: ix_model_registry_version; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_model_registry_version ON public.model_registry USING btree (version);


--
-- Name: ix_news_articles_article_url; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_news_articles_article_url ON public.news_articles USING btree (article_url);


--
-- Name: ix_news_articles_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_news_articles_created_at ON public.news_articles USING btree (created_at);


--
-- Name: ix_news_articles_detected_hazard; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_news_articles_detected_hazard ON public.news_articles USING btree (detected_hazard);


--
-- Name: ix_news_articles_is_breaking; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_news_articles_is_breaking ON public.news_articles USING btree (is_breaking);


--
-- Name: ix_news_articles_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_news_articles_latitude ON public.news_articles USING btree (latitude);


--
-- Name: ix_news_articles_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_news_articles_longitude ON public.news_articles USING btree (longitude);


--
-- Name: ix_news_articles_source_publisher; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_news_articles_source_publisher ON public.news_articles USING btree (source_publisher);


--
-- Name: ix_notifications_alert_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_notifications_alert_id ON public.notifications USING btree (alert_id);


--
-- Name: ix_notifications_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_notifications_created_at ON public.notifications USING btree (created_at);


--
-- Name: ix_notifications_is_read; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_notifications_is_read ON public.notifications USING btree (is_read);


--
-- Name: ix_notifications_user_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_notifications_user_id ON public.notifications USING btree (user_id);


--
-- Name: ix_ocean_data_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_ocean_data_latitude ON public.ocean_data USING btree (latitude);


--
-- Name: ix_ocean_data_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_ocean_data_longitude ON public.ocean_data USING btree (longitude);


--
-- Name: ix_ocean_data_station_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_ocean_data_station_id ON public.ocean_data USING btree (station_id);


--
-- Name: ix_ocean_data_timestamp; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_ocean_data_timestamp ON public.ocean_data USING btree ("timestamp");


--
-- Name: ix_predictions_hazard_type; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_predictions_hazard_type ON public.predictions USING btree (hazard_type);


--
-- Name: ix_predictions_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_predictions_latitude ON public.predictions USING btree (latitude);


--
-- Name: ix_predictions_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_predictions_longitude ON public.predictions USING btree (longitude);


--
-- Name: ix_predictions_timestamp; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_predictions_timestamp ON public.predictions USING btree ("timestamp");


--
-- Name: ix_report_media_report_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_report_media_report_id ON public.report_media USING btree (report_id);


--
-- Name: ix_risk_zones_center_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_risk_zones_center_latitude ON public.risk_zones USING btree (center_latitude);


--
-- Name: ix_risk_zones_center_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_risk_zones_center_longitude ON public.risk_zones USING btree (center_longitude);


--
-- Name: ix_risk_zones_updated_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_risk_zones_updated_at ON public.risk_zones USING btree (updated_at);


--
-- Name: ix_risk_zones_zone_name; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_risk_zones_zone_name ON public.risk_zones USING btree (zone_name);


--
-- Name: ix_social_media_posts_created_at; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_social_media_posts_created_at ON public.social_media_posts USING btree (created_at);


--
-- Name: ix_social_media_posts_detected_hazard; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_social_media_posts_detected_hazard ON public.social_media_posts USING btree (detected_hazard);


--
-- Name: ix_social_media_posts_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_social_media_posts_latitude ON public.social_media_posts USING btree (latitude);


--
-- Name: ix_social_media_posts_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_social_media_posts_longitude ON public.social_media_posts USING btree (longitude);


--
-- Name: ix_social_media_posts_platform; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_social_media_posts_platform ON public.social_media_posts USING btree (platform);


--
-- Name: ix_social_media_posts_post_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_social_media_posts_post_id ON public.social_media_posts USING btree (post_id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_users_uuid; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_users_uuid ON public.users USING btree (uuid);


--
-- Name: ix_weather_data_latitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_weather_data_latitude ON public.weather_data USING btree (latitude);


--
-- Name: ix_weather_data_longitude; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_weather_data_longitude ON public.weather_data USING btree (longitude);


--
-- Name: ix_weather_data_timestamp; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_weather_data_timestamp ON public.weather_data USING btree ("timestamp");


--
-- Name: alerts alerts_created_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.alerts
    ADD CONSTRAINT alerts_created_by_user_id_fkey FOREIGN KEY (created_by_user_id) REFERENCES public.users(id);


--
-- Name: audit_logs audit_logs_actor_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_actor_user_id_fkey FOREIGN KEY (actor_user_id) REFERENCES public.users(id);


--
-- Name: event_sources event_sources_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.event_sources
    ADD CONSTRAINT event_sources_event_id_fkey FOREIGN KEY (event_id) REFERENCES public.hazard_events(id);


--
-- Name: hazard_reports hazard_reports_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_reports
    ADD CONSTRAINT hazard_reports_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: hazard_reports hazard_reports_verified_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_reports
    ADD CONSTRAINT hazard_reports_verified_by_user_id_fkey FOREIGN KEY (verified_by_user_id) REFERENCES public.users(id);


--
-- Name: notifications notifications_alert_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_alert_id_fkey FOREIGN KEY (alert_id) REFERENCES public.alerts(id);


--
-- Name: notifications notifications_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: report_media report_media_report_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.report_media
    ADD CONSTRAINT report_media_report_id_fkey FOREIGN KEY (report_id) REFERENCES public.hazard_reports(id);


--
-- PostgreSQL database dump complete
--

