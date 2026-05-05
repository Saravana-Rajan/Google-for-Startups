# infra/

Infrastructure-as-code and deployment configuration for HireJays. The backend
`Dockerfile` lives at the project root; this folder holds Cloud Run service
manifests, Terraform modules (Firestore, Cloud Storage, IAM), Cloud Build
configs, and any environment-specific overlays. Anything that defines or mutates
GCP resources for the project belongs here.
