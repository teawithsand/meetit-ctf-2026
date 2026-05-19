package main

type summaryStat struct {
	Label string
	Value string
	Note  string
}

type alertItem struct {
	Name     string
	Severity string
	Owner    string
	Status   string
}

type maintenanceWindow struct {
	System string
	Start  string
	Impact string
}

type telemetryMetric struct {
	Name      string
	Current   string
	Direction string
	Note      string
}

type archiveCheck struct {
	Dataset string
	Window  string
	Status  string
}

type handoverEntry struct {
	Title   string
	Owner   string
	Due     string
	Summary string
}

type contractorNote struct {
	Title   string
	Channel string
	Summary string
}

type planStep struct {
	Phase string
	Note  string
}

type portalData struct {
	SummaryStats       []summaryStat
	Alerts             []alertItem
	MaintenanceWindows []maintenanceWindow
	Telemetry          []telemetryMetric
	ArchiveChecks      []archiveCheck
	HandoverEntries    []handoverEntry
	ContractorNotes    []contractorNote
	MaintenancePlan    []planStep
}

func loadPortalData() portalData {
	return portalData{
		SummaryStats: []summaryStat{
			{Label: "Live alarms", Value: "4", Note: "Two sensor drifts, one gate latency alert, one historian sync retry."},
			{Label: "Archive lag", Value: "6 min", Note: "Backfill queue remains inside the overnight threshold."},
			{Label: "Stations online", Value: "18/18", Note: "No dispatch-required outages in the regional corridor."},
		},
		Alerts: []alertItem{
			{Name: "South intake pressure", Severity: "Advisory", Owner: "Field ops", Status: "Stable at 6.1 bar"},
			{Name: "North relay latency", Severity: "Monitor", Owner: "Telemetry", Status: "24 ms average over 15 minutes"},
			{Name: "Historian sync retry", Severity: "Notice", Owner: "Platform", Status: "One delayed segment queued"},
		},
		MaintenanceWindows: []maintenanceWindow{
			{System: "Relay card swap", Start: "23:10 UTC", Impact: "One redundant lane in bypass"},
			{System: "Archive retention sweep", Start: "05:40 local", Impact: "Read-only export latency may spike"},
			{System: "Remote valve poll reset", Start: "06:20 local", Impact: "Transient status jitter expected"},
		},
		Telemetry: []telemetryMetric{
			{Name: "Intake manifold pressure", Current: "6.1 bar", Direction: "steady", Note: "Variance stayed below 1.2%"},
			{Name: "Gate actuator cycle time", Current: "2.4 s", Direction: "improving", Note: "Post-lubrication trend recovered"},
			{Name: "Relay lane checksum drift", Current: "0.02%", Direction: "steady", Note: "No operator action required"},
			{Name: "Archive replication backlog", Current: "11 segments", Direction: "falling", Note: "Next purge job clears residual queue"},
		},
		ArchiveChecks: []archiveCheck{
			{Dataset: "corridor-b/valve-history", Window: "05:00-05:30", Status: "indexed"},
			{Dataset: "river-bend/relay-audit", Window: "05:30-06:00", Status: "retained"},
			{Dataset: "south-intake/trend-capture", Window: "06:00-06:30", Status: "pending export"},
		},
		HandoverEntries: []handoverEntry{
			{Title: "Confirm historian backfill release", Owner: "M. Laird", Due: "06:45 local", Summary: "Resume deferred export after checksum parity clears."},
			{Title: "Review relay cabinet condensation logs", Owner: "J. Ortega", Due: "07:00 local", Summary: "Inspect overnight humidity spike against fan cycle record."},
			{Title: "Close contractor archive review", Owner: "R. Bevan", Due: "07:15 local", Summary: "Contractor package remains available through integration bundle."},
		},
		ContractorNotes: []contractorNote{
			{Title: "Integrator access bundle", Channel: "/src.zip", Summary: "Published for external audit and scripting review."},
			{Title: "Shared operator desk", Channel: "login", Summary: "Available only for scheduled rehearsal windows."},
			{Title: "Maintenance digest", Channel: "restricted", Summary: "Requires elevated annotations in the signed session payload."},
		},
		MaintenancePlan: []planStep{
			{Phase: "Precheck", Note: "Confirm the live archive export has quiesced before relay work begins."},
			{Phase: "Isolation", Note: "Move the secondary lane into bypass and confirm telemetry parity is stable."},
			{Phase: "Review", Note: "Engineering notes remain restricted until a maintenance-annotated session is active."},
		},
	}
}
