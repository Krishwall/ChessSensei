from getpass import getpass

import httpx

from app.supabase_client import supabase


def main():
    email = input("Supabase email: ").strip()
    password = getpass("Supabase password: ")

    try:
        # 1. Authenticate with Supabase.
        response = supabase.auth.sign_in_with_password(
            {
                "email": email,
                "password": password,
            }
        )

        session = response.session

        if session is None:
            print("Login failed: no session returned.")
            return

        access_token = session.access_token

        # Diagnose JWT verification independently of FastAPI.
        try:
            claims_response = supabase.auth.get_claims(access_token)

            if isinstance(claims_response, dict):
                claims = claims_response.get("claims", claims_response)
            else:
                claims = claims_response.claims

            print(
                "Response keys:",
                list(claims_response.keys())
                if isinstance(claims_response, dict)
                else "Object",
            )
            print("Claims keys:", list(claims.keys()))
            print("User ID:", claims.get("sub"))
            print("Email present:", bool(claims.get("email")))

        except Exception as exc:
            print("JWT verification failed.")
            print("Exception type:", type(exc).__name__)
            print("Exception:", str(exc))

        print("\nSupabase login successful.")

        # 2. Call a protected FastAPI endpoint.
        api_response = httpx.get(
            "http://127.0.0.1:8000/api/v1/games",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )

        print("FastAPI status:", api_response.status_code)

        if api_response.status_code == 200:
            print("JWT authentication successful!")
            print("Response:", api_response.json())
        else:
            print("API error:", api_response.text)

    except Exception as exc:
        print(f"Authentication test failed: {exc}")


if __name__ == "__main__":
    main()
