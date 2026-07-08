GitHub README Generator Architecture
Pipeline

GitHub URL/Username
        │
        ▼
GitHub REST/GraphQL APIs
        │
        ▼
Normalize into Internal JSON Schema
        │
        ├──────────────┐
        ▼              ▼
Deterministic Stats    Repo Analyzer
        │              │
        │              ▼
        │      Rank repositories
        │              │
        ├──────────────┘
        ▼
Skill Extraction
        │
        ▼
Repository Embeddings
        │
        ▼
User Customization
        │
        ▼
LLM Content Generation
        │
        ▼
Markdown Builder
        │
        ▼
README.md
Phase 1 — Data Collection
Input
GitHub Username
GitHub Profile URL
Fetch

Collect as much relevant profile information as possible.

Profile
User profile
Bio
Avatar
Location
Website
Social links
Followers
Following
Repositories
Repository metadata
Languages
Topics
README files
License
Stars
Forks
Watchers
Issues
Pull Requests (optional)
Organizations
Organizations
Pinned repositories
Contribution graph
APIs

Don't rely only on REST.

Use both:

REST API
GraphQL API

GraphQL is significantly better because it can fetch most information in a single request while reducing API calls.

Phase 2 — Normalize into JSON

Never expose raw GitHub responses throughout the application.

Instead, transform everything into a unified internal schema.

Example

{
  "profile": {},
  "repositories": [],
  "languages": {},
  "activity": {},
  "organizations": [],
  "social": {},
  "achievements": {}
}

This becomes the application's single source of truth.

Benefits

Decouples the application from GitHub APIs.
Easier testing.
Easier caching.
Easier future GitHub API migrations.
Every downstream component consumes the same format.
Phase 3 — Deterministic Analysis

Never ask the LLM questions that can be answered mathematically.

Instead, compute everything directly.

Activity

Compute

Total commits
Active days
Longest streak
Average commits per week
Languages

Calculate actual usage percentages.

Example

Python 45%
TypeScript 30%
Go 15%
Rust 10%
Repository Quality Score

Instead of asking

"Choose the best repositories."

Use a deterministic scoring algorithm.

Example

Score =
40% Stars
20% Forks
15% Recent Activity
10% Contributors
10% Documentation Quality
5% Tests

Rank repositories

Repo A
Repo B
Repo C
Repo D

Only after ranking should the LLM explain why those repositories are impressive.

Project Categories

Automatically classify repositories into categories such as:

AI
Web
Backend
Frontend
CLI
DevOps
Mobile
Game Development
Research
Data Engineering
Automation

This classification is deterministic and based on repository metadata, topics, languages, dependencies, and project structure.

Experience Summary

Compute values such as

Total repositories
Total stars
Most used language
Oldest project
Newest project
Average project size
Average commits
Largest repository
Most active repository
Phase 3.5 — Skill Extraction

Programming languages alone do not accurately represent a developer's expertise.

Analyze repositories to infer higher-level technical skills using:

Repository structure
Topics
Dependencies
Frameworks
Configuration files
README content
Build files
Infrastructure files

Infer skills such as:

Backend Development
Frontend Development
Machine Learning
Data Engineering
Cloud Computing
Docker
CI/CD
DevOps
System Design
Databases
API Development
Testing
Security
Infrastructure as Code
Mobile Development

Example

{
  "skills": {
    "Backend": 92,
    "Machine Learning": 81,
    "Docker": 87,
    "Cloud": 74,
    "CI/CD": 70,
    "Databases": 85,
    "Frontend": 48
  }
}

These inferred skills provide richer input for the README than language statistics alone and help generate stronger professional summaries.

Phase 3.6 — Repository Embeddings

Generate semantic embeddings for each repository using:

Repository descriptions
README files
Topics
Documentation
Repository metadata

Embeddings enable semantic understanding of repositories beyond languages and stars.

Benefits

Cluster similar repositories
Discover hidden relationships
Improve repository categorization
Enable semantic search
Diversify showcased projects

Example

Instead of showcasing:

Python API
Python API
Python API
Python API

Select a more representative portfolio:

AI Project
Full-Stack Web Application
DevOps Automation Tool
CLI Utility

This creates a more balanced and representative showcase of the developer's work while still respecting deterministic repository rankings.

The embeddings also provide a foundation for future features such as semantic repository search and intelligent project recommendations.

Phase 4 — User Preferences

Customize the generated README based on its intended audience.

Ask the user for the target audience.

Options

Recruiter
Open Source
Startup Founder
Freelancer
Research
General

Different audiences prioritize different information.

Example

Recruiter Layout
Banner
Tech Stack
Top Projects
Stats
Contact
Open Source Layout
Banner
Contribution Graph
OSS Projects
Maintainer Projects
Tech Stack
Phase 5 — LLM Content Generation

This is where AI provides the most value.

Provide the LLM with structured JSON instead of raw GitHub data.

Example input

Profile
Top 4 repositories
Repository summaries
Language statistics
Skill extraction results
Repository embeddings
Achievements
Contribution statistics

The LLM should generate:

Professional bio
About Me
Project summaries
Repository highlights
Skills section
Fun facts
Future goals
Markdown descriptions

The LLM should never compute statistics or rankings.

Its responsibility is to write polished, engaging content using the structured information it receives.

Phase 6 — Layout Engine

Treat the README like a website built from interchangeable templates.

Available templates

Minimal
Modern
Developer
Corporate
Dark
Colorful
Terminal
Glassmorphism
Neon

Each template defines:

Banner
Cards
Statistics layout
Section ordering
Icons
Alignment
Spacing
Styling

The content remains unchanged.

Only the presentation changes.

Phase 7 — Charts

Charts should be generated programmatically, not by the LLM.

Examples

Language Pie Chart
Commit Heatmap
Contribution Timeline
Repository Distribution
Stars Timeline
Commit Frequency
Project Categories
Tech Radar

Possible technologies

Mermaid
SVG Generation
Chart.js (rendered to images)
Phase 8 — README Builder

Finally, assemble the README using the selected template, generated content, computed statistics, inferred skills, charts, and repository highlights.

Example structure

# Banner

## About Me

## Tech Stack

## Skills

## GitHub Stats

## Activity

## Top Projects

## Achievements

## Contact

## Fun Facts