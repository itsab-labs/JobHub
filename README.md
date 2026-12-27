# JobHub

JobHub runs multiple job searches from a single command. You can save search terms, locations and filters in JSON profiles and reuse them across runs. The current version searches Adzuna from the command line and combines duplicate listings found in the same run.

I started JobHub as a personal tool and a portfolio project. I wanted to search for terms such as “Bioinformatiker”, “Bioinformatics” and “Computational Biologist” without repeating the same steps or reading the same listing twice. It is also a way to practise Python, API integration and, as the project grows, database design and web development.

# Current features: 

- Search Adzuna directly from the command line using a job title and optional filters.
- Load one or more search profiles from a JSON file. Each profile can contain
  multiple search terms and locations.
- Combine duplicate listings within a single run using the provider, country code
  and listing ID.
- Display supported application messages in German or English using JSON
  translation files. If a translation is missing, JobHub tries the default
  language. If the key is missing there too, JobHub displays the key itself.
  The command-line help is not yet localised through these files.

## Quick start on Windows

Run these commands in PowerShell from the JobHub project directory.
JobHub requires **Python 3.12 or later**.

### 1. Set up the Python environment

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Check that `py --version` reports Python 3.12 or later. The commands below use
the virtual environment's Python directly, so you do not need to activate it.

### 2. Configure Adzuna access

If you do not already have a `.env` file, copy the example:

```powershell
Copy-Item .env.example .env
```

[Register for Adzuna API access](https://developer.adzuna.com/signup) and enter
the credentials from your developer dashboard in `.env`, using the variable
names shown in `.env.example`.

### 3. Run your first search

```powershell
.\.venv\Scripts\python.exe -m jobhub --jobs "DevOps" --country at --location Wien --quick
```

This searches for DevOps jobs in Vienna. With `--quick`, JobHub requests only
the first page, with up to five results per search combination.

To see all available options:

```powershell
.\.venv\Scripts\python.exe -m jobhub --help
```


## Usage examples
```
# Search directly by job title.
.\.venv\Scripts\python.exe -m jobhub --jobs "System Engineer"

# Create a JSON search profile template.
.\.venv\Scripts\python.exe -m jobhub --create_job_template --filename joblist.json

# Edit joblist.json, then run the profiles in that file.
.\.venv\Scripts\python.exe -m jobhub --load_config_file joblist.json

# Run the same profiles, requesting only the first page per search combination.
.\.venv\Scripts\python.exe -m jobhub --load_config_file joblist.json --quick
```

To run a search or create a template, choose exactly one of `--jobs`,
`--load_config_file` or `--create_job_template`. By default, searches use
Austria (`at`) and look for listings from the past 30 days.

## JSON search profiles

### A minimal profile

```json
{
  "jobs": "System Engineer"
}
```

### A profile with additional filters

```json
{
  "jobs": "DevOps",
  "country": "at",
  "location": "Wien",
  "distance": 20,
  "salary_min": 0,
  "full_time_only": false,
  "max_days_old": 30,
  "exclude": "Java C# Softwareentwicklung"
}
```

### Multiple search terms and locations in one profile

```json
{
  "jobs": ["DevOps", "Platform Engineer", "System Engineer"],
  "country": "at",
  "location": ["Wien", "Graz", "Linz"],
  "distance": 20
}
```

JobHub searches for each of the three terms in each of the three locations,
giving **nine search combinations**. Each combination starts with one page.
Without `--quick`, additional pages can result in further API requests.

### Multiple profiles in one file

```json
[
  {
    "jobs": ["DevOps", "Platform Engineer"],
    "country": "at",
    "location": ["Wien", "Graz"]
  },
  {
    "jobs": "Bioinformatiker",
    "country": "de",
    "location": "Berlin"
  }
]
```

The first profile produces four search combinations. The second adds one
search for `Bioinformatiker` in Berlin. Each profile keeps its own filters.

## Roadmap

### v0.1 – CLI

- [ ] Apply the sorting options to Adzuna searches.
- [ ] Localise the command-line help.
- [ ] Log search progress, result counts and errors without exposing API credentials.
- [ ] Add automated tests for successful searches and API errors without calling Adzuna.

### v0.2 – SQLite

- [ ] Store listings in SQLite and update them on repeat imports without creating duplicates.
- [ ] Record when each listing was first and last found.
- [ ] Skip invalid listings and record why they were rejected.
- [ ] Roll back database changes if an import fails, and test that no partial results remain.

### v0.3 – Flask: Browse listings

- [ ] Show stored listings, their details and links to the original adverts.
- [ ] Add filters to the listings page.
- [ ] Show listings first found in the last successful import.

### v0.4 – Flask: Manage listings

- [ ] Start an import from the web interface.
- [ ] Bookmark or hide listings.
- [ ] Add personal notes and track application status.
- [ ] Show either all available job listings or only newly found since date xy

### GitHub Actions – Continuous integration

- [ ] Run the test suite automatically on pushes and pull requests.
- [ ] Include SQLite import tests that use a temporary database.

### Docker – Containerisation

- [ ] Build a Docker image and run JobHub in a container.
- [ ] Use Docker Compose to start JobHub and keep the SQLite database across container replacements.

### Later – Scheduled imports and monitoring

- [ ] Run imports on a schedule and record the outcome of each run.
- [ ] Use Prometheus to track import duration, failures and the time of the last successful import.
- [ ] Build a Grafana dashboard that makes failed or overdue imports easy to spot.

### External Configuration

Move configurable application settings and search defaults from `jobhub/config.py` into a dedicated `config.toml` file.

The configuration file is intended to contain:

- Application language, shared across the CLI and the future Flask interface.
- Default country and maximum job listing age.
- Additional search defaults where appropriate.
- Number of results requested per API page.
- Maximum number of pages retrieved per individual search.

TOML was selected because it provides a human-readable configuration format with support for comments, native data types and structured sections. It can be read using Python's standard library without introducing additional dependencies.

The existing `jobhub/config.py` will remain responsible for loading, validating and providing configuration values. Individual JSON search profiles will continue to override global search defaults where applicable.

Internal constants, provider-specific restrictions, supported languages, templates and path resolution will remain managed by the application. English will remain the fixed fallback language, and quick mode will continue to request a single page with up to five results, independently of the configured pagination settings.

API credentials will continue to be managed separately through environment variables.

### Future Feature – Search History & Analytics (Priority 4)

After completing the core database integration and Flask user interface, JobHub may be extended with historical search tracking and statistical analysis.

Planned functionality:

- Persistent identification of individual search combinations (`search_id`).
- Tracking of individual search executions (`search_run_id`).
- Storage of search parameters and execution timestamps.
- Tracking of total reported, retrieved, unique, newly discovered and previously known job listings.
- Historical analysis of job availability by job title, location, country and time.
- Identification of particularly productive or unproductive search combinations.
- Visualization of trends and search statistics within the Flask interface.
- Optional analysis of overlaps between different search combinations.

**Implementation priority:** Low (Priority 4).

This feature is intentionally postponed until the core functionality of JobHub is stable and usable. Its implementation must not delay the completion of the initial portfolio project.