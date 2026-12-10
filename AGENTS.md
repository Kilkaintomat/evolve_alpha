For the bundled NABLA workstation, start with [START-HERE.md](START-HERE.md) and [the client instructions](nabla/AGENTS.md). From the archive root run `evo-report` or `evo-plot` with `.\start-nabla.ps1` in Windows x64 PowerShell or `bash start-nabla.sh` on Linux x86_64. Server evolution uses Linux and Bash. The local stock runner and its pre-start skill also run on Windows with the engine Python. Follow the matching workstation steps in [the SSH guide](docs/server-deployment-ssh.md).

# Open Study calculations

For the user's nine Open Study alphas, use the shared top-90 universe and the
weekly entrypoint `scripts.open_study_liq90_weekly_20261103.py` unless the user
explicitly changes the protocol. Execute only on the first market session of
each ISO week, using the preceding close. Pending orders also wait for that
weekly session.

Stock borrow is fixed at 2% per year, accrued over calendar days. Do not add
the key rate or any spread to stock borrow, and do not increase that rate in
stress scenarios. Stress applies only to trading costs.

Submit calculations through `python -m alpha_view submit` so each request
starts a viewer on the next available port. Preserve existing listeners and
return the actual new URL. Report mean daily maximum absolute stock weight
relative to NAV, including cash days and netting positions in the pool.

When comparing returns, identify the alpha or pool, date interval, universe,
execution model and cost assumptions. Preserve earlier runs and distinguish
historical results using superseded assumptions from the current protocol.

The additional monthly F20_SN comparison uses
`scripts/open_study_f20_monthly_20261103.py`, without replacing the weekly run.
Monthly orders execute only on the first market session of each calendar month,
including residuals and exits. Compare monthly/weekly over matching dates.
