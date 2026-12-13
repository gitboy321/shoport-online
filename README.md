# Shoport Luxe — public portfolio demo

This is a separate clean copy of the existing Django + Luxe project, using PostgreSQL on Render and a bundled 60-product sample catalog. It has no local customer data, local credentials or original SQLite database.

## Publish

1. Extract this ZIP. In GitHub, create a new **private** repository called shoport-online. Do not initialize it with a README or .gitignore.
2. Open the extracted Shoport_Online directory in VS Code (the directory containing manage.py and render.yaml). In its terminal:
   ```
   git init
   git add .
   git commit -m "Deploy Shoport Luxe"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/shoport-online.git
   git push -u origin main
   ```
   Replace YOUR_USERNAME with your GitHub username; sign in through Git if prompted.
3. At https://dashboard.render.com/ choose New > Blueprint, connect GitHub and select shoport-online.
4. The blueprint creates a free web service and free PostgreSQL database. Review both plans before deploying. Enter a strong, unique demo admin password in DEMO_ADMIN_PASSWORD (do not reuse your personal password or paste it in chat).
5. Deploy and wait for success in the logs. Open the actual assigned HTTPS service URL. Open /admin/ using username shopowner and the password you set. /dashboard/ is the staff sales dashboard. On future restarts the initial admin is not reset.
6. Try invented customer details and test cash on delivery. No real charges, shipments or email delivery occur.
7. Optional: set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in Render's private environment to a Razorpay **test** key pair, then redeploy. Never use live keys.

## Limitations

Free Render PostgreSQL expires after 30 days, and the free web service sleeps when idle. Review the provider's free plan limits. A paid data plan or alternative durable hosting is needed for long-term storage.
Sample product images are packaged as static assets; the free service does not provide persistent image uploads. Product price, stock and visibility can be changed in admin. Adding new catalog entries or photographs requires a source update.
Outbound Gmail notification is intentionally disabled in this public demo; dashboard notifications are stored in PostgreSQL. Your original PC app, Gmail credentials, test accounts and order history are untouched.
This is not a production store: do not use real contact details, payment cards or actual shipping addresses. Production requires hardened authentication, backup, verified payments, image storage, privacy and commerce controls.
