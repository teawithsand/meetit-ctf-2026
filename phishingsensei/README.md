# phishingsensei

This task validates submitted HTML by rendering it in Chromium and comparing the result against a baked reference image.

The baked reference image used by the running service is copied from `organizer/rendered.png` into the image at build time as `/app/artifacts/target.png`.

## Rerender The Reference Image

Update these files first:

- `organizer/target.html`
- `organizer/target.css`

Then rerender the baked reference image:

```bash
cd /home/workspace/boatctf/tasks/phishingsensei
printf 'asdf\n' | sudo -S ./organizer/render_target.sh boatctf/phishingsensei:latest
```

What this does:

- builds the task image
- renders `organizer/target.html` with `organizer/target.css`
- writes the resulting screenshot to `organizer/rendered.png`

After rerendering, rebuild the task image so the updated `organizer/rendered.png` is copied into the image as the new target.

## Rebuild This Task

To rebuild the local Docker image:

```bash
cd /home/workspace/boatctf/tasks/phishingsensei
printf 'asdf\n' | sudo -S docker build -t boatctf/phishingsensei:latest .
```

To refresh the downloadable verifier tarball:

```bash
cd /home/workspace/boatctf/tasks/phishingsensei
printf 'asdf\n' | sudo -S ./organizer/build_verifier_tarball.sh boatctf/phishingsensei:latest
```

To rebuild through the CTF automation:

```bash
cd /home/workspace/boatctf
ansible-playbook playbooks/build_task_images.yml -e '{"ctf_selected_tasks":["phishingsensei"]}'
```

## Recommended Update Flow

When you change the target HTML or CSS, use this order:

```bash
cd /home/workspace/boatctf/tasks/phishingsensei
printf 'asdf\n' | sudo -S ./organizer/render_target.sh boatctf/phishingsensei:latest
printf 'asdf\n' | sudo -S docker build -t boatctf/phishingsensei:latest .
printf 'asdf\n' | sudo -S ./organizer/build_verifier_tarball.sh boatctf/phishingsensei:latest
```

That sequence keeps these in sync:

- `organizer/rendered.png`
- the built image's `/app/artifacts/target.png`
- `downloads/verifier-image.tar.gz`