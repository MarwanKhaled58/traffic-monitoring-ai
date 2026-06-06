\# Database Schema v1



\## Technology



Database: PostgreSQL

Extension: PostGIS



\---



\# Sessions



Stores each counting session.



| Field | Type |

|---------|---------|

| id | UUID |

| mode | VARCHAR |

| status | VARCHAR |

| location\_name | VARCHAR |

| location\_point | GEOMETRY(Point,4326) |

| started\_at | TIMESTAMP |

| ended\_at | TIMESTAMP |

| created\_at | TIMESTAMP |



\---



\# Videos



Stores uploaded video metadata.



| Field | Type |

|---------|---------|

| id | UUID |

| session\_id | UUID |

| file\_path | TEXT |

| file\_name | VARCHAR |

| duration\_seconds | INTEGER |

| resolution\_width | INTEGER |

| resolution\_height | INTEGER |

| fps | FLOAT |

| file\_size\_mb | FLOAT |

| validation\_status | VARCHAR |

| created\_at | TIMESTAMP |



\---



\# Counting Lines



Stores user-defined counting line.



| Field | Type |

|---------|---------|

| id | UUID |

| session\_id | UUID |

| x1 | INTEGER |

| y1 | INTEGER |

| x2 | INTEGER |

| y2 | INTEGER |

| allowed\_direction | VARCHAR |

| created\_at | TIMESTAMP |



\---



\# Processing Jobs



Stores async processing jobs.



| Field | Type |

|---------|---------|

| id | UUID |

| session\_id | UUID |

| status | VARCHAR |

| progress | INTEGER |

| error\_message | TEXT |

| started\_at | TIMESTAMP |

| completed\_at | TIMESTAMP |

| created\_at | TIMESTAMP |



\---



\# Vehicle Events



Stores counted vehicles only.



| Field | Type |

|---------|---------|

| id | UUID |

| session\_id | UUID |

| tracking\_id | INTEGER |

| vehicle\_type | VARCHAR |

| confidence | FLOAT |

| counted\_at | TIMESTAMP |

| frame\_number | INTEGER |

| movement\_direction | VARCHAR |



\---



\# Count Summaries



Stores final aggregated counts.



| Field | Type |

|---------|---------|

| id | UUID |

| session\_id | UUID |

| vehicle\_type | VARCHAR |

| count | INTEGER |



\---



\# MVP Storage Rule



Do NOT store every detection frame.



Store only:



\- Session metadata

\- Video metadata

\- Counted vehicle events

\- Final count summaries

