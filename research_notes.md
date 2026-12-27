# Research notes

## Research plan
Before starting the timer on my token, id want to map out everything I want to find out.

### Site map
- Which pages and features exist?
- What does each feature do in the UI?
- How does the GUI look like?

### Request layout
| Feature | Method + endpoint | Parameters / body | Headers / cookies needed | Response shape |

Create a spreadsheet and fill in the gaps for each of those fields

### Authentication and session
- How is the key used?
- What cookies get set, and by which request?
- Are there more tokens? Where do they come from? How long do they last? -> most likely not relevent for this exercise

### Anti-bot checks / Rate limits
- Which headers are actually required?
- Is there a JS challenge, or a value computed in JS?
- Anything based on fingerprints or behavior?

### Lookup (finding ids)
- Which entity types exist? (places, hashtags, people)
- One endpoint per type, or one shared endpoint with a type parameter?
- How does matching work?
- How many results per lookup? Can I ask for more?
- What do ids look like?

### Search
- Every filter from the UI **and** from the JS bundle (look for parameters the UI doesn't show)
- The format and valid values of each filter
- Can filters be combined? Several ids of the same type?
- Sorting options?

### Rate limits
- The limit per IP? Per key? Per endpoint?
- What happens when you exceed it?
- Calculation: 10 proxies × the per-IP limit >= 20 lookups/s and 5 searches/s?

### Proxies
- Does each proxy work? Its latency?

### Errors and edge cases
- Empty results, invalid ids, special characters, very long text, Unicode

### Output design
- Which fields I keep and drop for each entity type and for posts, and why
- My clean JSON format


## Browser based research
