-- A Slurm cluster reached by ssh with the user's own key, as one Lua file (hooks API 2,
-- docs/remote-execution.md): the settings of a JSON profile, and functions of the job.
--   mantra site check slurm_ssh.lua
--   mantra job submit --profile slurm_ssh.lua -- fit model.json events.json --bundle run
api_version = 2

local root = "/scratch/mantra/jobs"
local host = { "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "mantra@cluster.example.org" }

local states = {}
for _, code in ipairs { "PD", "CF" } do states[code] = "queued" end
for _, code in ipairs { "R", "CG" } do states[code] = "running" end
for _, code in ipairs { "CD", "F", "CA", "TO", "NF", "OOM" } do states[code] = "ended" end

profile = {
  name = "slurm-over-ssh-lua",
  transport = { kind = "command", argv = host },
  site = {
    staging_root = root,
    mantra = "/opt/mantra/bin/mantra",
    timeout_seconds = 60,
  },
  manager = {
    kind = "batch",
    name = "slurm",
    submit = "sbatch --parsable --job-name={job_id} --output={remote_dir}/manager.out"
      .. " --partition={queue} --cpus-per-task={cpus} --time={time_limit_minutes} {script}",
    submit_id_pattern = "^(\\d+)",
    status = "squeue -h -j {manager_id} -o %t 2>/dev/null || true",
    cancel = "scancel {manager_id}",
    find = "squeue -h -n {job_id} -o %i",
  },
}

function map_status(raw)
  local code = string.match(raw, "^%s*(%S+)")
  if code == nil then return "absent" end
  return states[code] or "unknown"
end

-- A simulation is short whatever its size; a fit gets a minute a subject, at least an hour.
function resources(job)
  local minutes = 60
  if job.command ~= "simulate" then
    minutes = math.max(minutes, job.subjects or 0)
  end
  return { queue = "batch", cpus = job.threads or 1, time_limit_minutes = minutes }
end

function header(job)
  return { "#SBATCH --comment=" .. job.command }
end

function environment(job)
  return {
    "export OMP_NUM_THREADS=1",
    "export MANTRA_SITE_CPUS=" .. job.resources.cpus,
  }
end
