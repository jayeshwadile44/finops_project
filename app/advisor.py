"""Turn billed costs into review actions. Rules only: no resource is read or changed."""

# family: (keywords, title, why, steps, verify, low %, high %, effort, risk, owner, commands)
PLAYBOOKS = {
    "Compute": (("elastic compute cloud", "ec2", "compute engine", "virtual machines", "kubernetes", "container", "fargate"),
        "Right-size and schedule compute",
        "Compute is usually billed for every hour a machine runs, whether it is busy or not.",
        ["List instances with 14 days of CPU and memory utilisation.",
         "Stop or delete idle machines and unattached disks after the owner confirms.",
         "Move machines with low peak utilisation one size down, starting outside production.",
         "Schedule development and test machines off at night and at weekends.",
         "For the steady remainder, price a 1-year commitment before buying it."],
        "Compare daily compute cost and latency for 7 days before and after.", 10, 30, "Medium", "Medium", "Platform team",
        {"AWS": "aws compute-optimizer get-ec2-instance-recommendations",
         "GCP": "gcloud recommender recommendations list --project=PROJECT_ID --location=ZONE --recommender=google.compute.instance.MachineTypeRecommender",
         "Azure": "az advisor recommendation list --category Cost --output table"}),
    "Database": (("relational database", "rds", "cloud sql", "sql database", "dynamodb", "cosmos", "spanner", "database", "redis", "cache"),
        "Tune database capacity",
        "Managed databases are often sized for a peak that rarely happens.",
        ["Record peak CPU, connections, memory and IOPS for each database.",
         "Stop unused non-production databases or remove them after a final backup.",
         "Downsize one class where peaks stay well under capacity.",
         "Review storage autoscaling, old snapshots and high-availability on test systems."],
        "Check query latency and error rate after the change; keep a rollback window.", 10, 25, "Medium", "High", "Database owner",
        {"AWS": "aws rds describe-db-instances --query \"DBInstances[].[DBInstanceIdentifier,DBInstanceClass,MultiAZ]\" --output table",
         "GCP": "gcloud sql instances list --project=PROJECT_ID",
         "Azure": "az sql server list --output table"}),
    "Analytics": (("athena", "bigquery", "synapse", "redshift", "glue", "dataflow", "dataproc", "databricks", "emr", "kinesis", "pub/sub", "composer"),
        "Reduce data scanned and pipeline runtime",
        "Query and pipeline charges grow with the data read and the time workers run.",
        ["Rank queries and jobs by bytes scanned or worker hours.",
         "Partition and cluster large tables, and select only the columns needed.",
         "Set a per-query bytes limit and table or partition expiry.",
         "Autoscale or shut down idle clusters and streaming jobs."],
        "Run the same queries before and after and compare bytes scanned and results.", 10, 35, "Medium", "Low", "Data team",
        {"AWS": "aws athena list-work-groups",
         "GCP": "bq query --use_legacy_sql=false \"SELECT user_email, SUM(total_bytes_billed) AS billed FROM `region-us`.INFORMATION_SCHEMA.JOBS_BY_PROJECT WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY) GROUP BY 1 ORDER BY 2 DESC\"",
         "Azure": "az synapse workspace list --output table"}),
    "Storage": (("simple storage", "s3", "cloud storage", "storage", "elastic block", "ebs", "elastic file", "backup", "blob", "glacier", "artifact"),
        "Apply storage lifecycle rules",
        "Stored data is billed every month until someone moves or deletes it.",
        ["Break storage down by bucket or account, class and age.",
         "Add lifecycle rules that move cold data to a cheaper tier, after checking retrieval fees.",
         "Expire incomplete uploads, old object versions and unneeded snapshots.",
         "Confirm retention obligations before deleting anything."],
        "Compare stored GB by class one month after the rule is live.", 10, 30, "Low", "Medium", "Application owner",
        {"AWS": "aws s3api list-buckets --query \"Buckets[].Name\"",
         "GCP": "gcloud storage buckets list --project=PROJECT_ID",
         "Azure": "az storage account list --output table"}),
    "Networking": (("virtual private cloud", "vpc", "network", "bandwidth", "data transfer", "load balanc", "nat", "cloudfront", "cdn", "route 53", "dns", "ip address"),
        "Trace network and public IP charges",
        "Idle public IP addresses, NAT gateways and load balancers are billed even with no traffic.",
        ["Split the charge by usage type: public IPv4, NAT gateway, data transfer, load balancer.",
         "Release unused public IP addresses and delete load balancers with no targets.",
         "Use private endpoints for storage and API traffic that currently goes through NAT.",
         "Keep chatty services in the same region and cache repeated downloads."],
        "Check connectivity, then compare the next 7 days of network charges.", 5, 25, "Low", "Medium", "Network team",
        {"AWS": "aws ec2 describe-addresses --query \"Addresses[?AssociationId==null].PublicIp\"",
         "GCP": "gcloud compute addresses list --filter=\"status=RESERVED\" --project=PROJECT_ID",
         "Azure": "az network public-ip list --query \"[?ipConfiguration==null].name\" --output table"}),
    "Observability": (("cloudwatch", "logging", "monitor", "log analytics", "trace", "application insights", "cloudtrail"),
        "Cut log and metric volume",
        "Logs kept forever and debug-level messages are a common silent cost.",
        ["Find the log groups or sources that ingest the most.",
         "Set a retention period on every group that has none.",
         "Turn off debug logging in production and drop duplicate streams.",
         "Delete unused dashboards, alarms and custom metrics."],
        "Compare daily ingested GB and make sure required alerts still fire.", 15, 40, "Low", "Low", "Application owner",
        {"AWS": "aws logs describe-log-groups --query \"logGroups[?retentionInDays==null].logGroupName\"",
         "GCP": "gcloud logging sinks list --project=PROJECT_ID",
         "Azure": "az monitor log-analytics workspace list --output table"}),
    "Serverless": (("lambda", "cloud run", "functions", "app engine", "app service", "api gateway"),
        "Tune serverless memory and concurrency",
        "Serverless cost follows requests, run time and the memory allocated.",
        ["Rank functions or services by total run time.",
         "Benchmark lower and higher memory settings; pick the cheapest that meets latency.",
         "Remove minimum instances that are not needed and batch small events."],
        "Compare cost per 1,000 requests and error rate.", 5, 20, "Low", "Low", "Application owner",
        {"AWS": "aws lambda list-functions --query \"Functions[].[FunctionName,MemorySize]\" --output table",
         "GCP": "gcloud run services list --project=PROJECT_ID",
         "Azure": "az functionapp list --output table"}),
    "Other": ((), "Review this charge with its owner",
        "No specific rule matches this service.",
        ["Open the provider cost view and group this service by usage type or SKU.",
         "Name an owner and confirm the resource is still needed.",
         "Set a budget alert for the service."],
        "Record a baseline now and compare next month.", 0, 10, "Low", "Low", "Service owner",
        {"AWS": "aws ce get-cost-and-usage help", "GCP": "gcloud billing budgets list --billing-account=ACCOUNT_ID",
         "Azure": "az consumption budget list"}),
}
NOT_ACTIONABLE = ("tax", "rounding", "gst", "vat")


def category(service):
    name = service.lower()
    for family, play in PLAYBOOKS.items():
        if any(word in name for word in play[0]):
            return family
    return "Other"


def actionable(service):
    return service.lower().strip() not in NOT_ACTIONABLE


def playbook(service, provider):
    family = category(service)
    _, title, why, steps, verify, low, high, effort, risk, owner, commands = PLAYBOOKS[family]
    return dict(family=family, title=title, why=why, steps=steps, verify=verify, low_pct=low, high_pct=high,
                effort=effort, risk=risk, owner_role=owner, command=commands.get(provider, ""))
