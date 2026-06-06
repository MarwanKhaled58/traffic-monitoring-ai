\# Project Decisions



\## Decision 1: Database



We will use PostgreSQL + PostGIS.



Reason:

\- Strong support for location data

\- Better for future GIS analysis

\- Better for structured traffic analytics



\## Decision 2: AI Pipeline



We will use:



\- YOLO26n for vehicle detection

\- ByteTrack for tracking

\- Ultralytics Object Counter for counting



\## Decision 3: MVP Input Mode



The first MVP will start with uploaded video mode.



Live mobile camera mode will be added later.



\## Decision 4: Counting Direction



The MVP will count only one selected direction.



The user manually draws one counting line and selects the allowed movement direction.

