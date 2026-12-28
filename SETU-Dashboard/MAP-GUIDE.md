# SETU | Maharashtra investigation map

Open SETU.html directly for the offline demo. For live submissions use Start SETU.cmd in the existing project. Refresh an older browser tab. Select Investigation map. All mapped data is fictional.

## A two-minute demonstration

1. Open Transport and select Satara as the district. Pick a directional route from the list. Orange marks the selected route. Arrows connect approximate district positions, with no information about roads, intermediate stops or actual paths. The starting register contains 320 reports with both endpoints and 161 with incomplete routes.
2. Choose Reset map and Person matches. Select a filing-district pair and Compare pair to check the identity fields. Journey matches works the same way. Dashed lines are model suggestions between reports. They do not establish travel. Include secondary expands the queue.
3. Reset the map and open Recruitment. Select Pune and choose Agency evidence trail from the evidence filter. Inspect a source note, the reported statement and the agency link. The eight supplemental location notes are demonstration material created for this map. Switch off Include demo notes to hide them. Missing locations remain unknown.
4. Choose Agency evidence to inspect the supporting reports. Map evidence returns to the map scoped to that proposal. Switch between Reports and Transport to separate filing districts and journey endpoints. Reset map clears this scope.
5. In live mode enter an optional recruitment district and matching source note in New complaint. These are manually supplied fields. A recruiter name alone never sets a location. Open Map report after submission and choose Recruitment. Use fictional adult data only.

## Reading the display

The map draws up to eight groups at once to reduce clutter. Every available group is in the scrollable list. The district numbers count reports or pairs touching the district, so a connection can appear at both ends. Month uses the recorded journey date. A filtered pair includes both reports if one meets all report filters. Strong and other indicators come from the graph screening rules. The agency evidence filter uses the actual support IDs of proposed links. Multiple reports can describe the same event. Counts do not estimate risk, prevalence, unique people or proven offences.

The 36 district outlines are simplified visualization geometry. Sixteen districts have simulation coverage. The other 20 are grey. District markers are interior label points. Click a region or use the district selector. Zoom in and scroll to pan. The map is embedded and makes no map service requests.

## Sources and verification

- Geometry adapted from Guneet Narula, Indian District Boundaries, with DataMeet contributors. The source and MIT license are included in the map source package. https://github.com/guneetnarula/indian-district-boundaries/tree/master/topojson/state-wise
- District names and count checked against the Maharashtra Planning Department. https://plan.maharashtra.gov.in/en/36-districts/
- Run python map_data.py to regenerate SVG geometry with Shapely. Run python build.py to rebuild SETU.html. Run test_map.py for live and offline checks, and map_integration.py to test a submission on an isolated port. These tests use the project's Chrome and Playwright installation.
- The frozen V0.3 archive is a separate snapshot from before the map integration. Run python freeze_fir.py from the dashboard directory to verify it. Shared XLM-R encoder files are referenced by checksum and require the original workspace.
