import requests
import json
import time

BASE_URL = 'http://localhost:5000'

def p(msg):
    print(f"\n[{msg}]")

def run_test():
    p("Testing Health Endpoint")
    resp = requests.get(f"{BASE_URL}/health")
    print(resp.status_code, resp.json())
    
    username = f"user_{int(time.time())}"
    password = "password123"
    
    p("1. Registering")
    resp = requests.post(f"{BASE_URL}/auth/register", json={"username": username, "password": password})
    print(resp.status_code, resp.json())
    
    p("2. Logging in Device A")
    resp = requests.post(f"{BASE_URL}/auth/login", json={"username": username, "password": password, "device_info": "iPhone 13"})
    print(resp.status_code, resp.json())
    data_a = resp.json()
    token_a = data_a['access_token']
    device_id_a = data_a['device_id']
    
    p("2. Logging in Device B")
    resp = requests.post(f"{BASE_URL}/auth/login", json={"username": username, "password": password, "device_info": "MacBook Pro"})
    print(resp.status_code, resp.json())
    data_b = resp.json()
    token_b = data_b['access_token']
    device_id_b = data_b['device_id']
    
    p("Fetching devices using Token A")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    resp = requests.get(f"{BASE_URL}/devices", headers=headers_a)
    print(resp.status_code, resp.json())

    p("Discovering available classes using database directly (we didn't build a list classes endpoint)")
    # Let's just create a short script part to get a class_id
    # Alternatively we can just use the provided docker-compose db context but for this script we can just try to hit favourites list first
    p("3. Add favourite class")
    # We will need a valid class_id. I will just rely on the test_flow seeing the result. The backend already seeded classes, so let's try to get one using psycopg2
    import psycopg2
    from psycopg2.extras import RealDictCursor
    try:
        conn = psycopg2.connect("postgresql://postgres.dggrxzqnmczrmiawebfd:ZqQuCx4PRJbdK4kg@aws-1-ap-southeast-1.pooler.supabase.com:6543/postgres")
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT id FROM classes LIMIT 1")
        row = cur.fetchone()
        class_id = row['id']
        cur.close()
        conn.close()
    except Exception as e:
        print("Failed to get class_id", e)
        return

    resp = requests.post(f"{BASE_URL}/favourites/", json={"class_id": class_id}, headers=headers_a)
    print(resp.status_code, resp.json())
    
    p("4. Disable device A (via Token B)")
    headers_b = {"Authorization": f"Bearer {token_b}"}
    resp = requests.delete(f"{BASE_URL}/devices/{device_id_a}", headers=headers_b)
    print(resp.status_code, resp.json())
    
    p("5. Verify Device A token is unusable (Trying to GET devices)")
    resp = requests.get(f"{BASE_URL}/devices", headers=headers_a)
    print(resp.status_code, resp.json())

    p("6. TESTING HARDWARE_ID EVICTION")
    hardware_id = "physical-iphone-xyz"
    p("Logging in User 1 on Hardware X")
    resp = requests.post(f"{BASE_URL}/auth/login", json={"username": username, "password": password, "hardware_id": hardware_id, "device_info": "User 1 Phone"})
    data_1 = resp.json()
    token_1 = data_1['access_token']
    
    p("Verifying User 1 can access /devices")
    resp = requests.get(f"{BASE_URL}/devices", headers={"Authorization": f"Bearer {token_1}"})
    print("User 1 access status:", resp.status_code)

    p("Logging in User 1 (or another user) AGAIN on same Hardware X")
    resp = requests.post(f"{BASE_URL}/auth/login", json={"username": username, "password": password, "hardware_id": hardware_id, "device_info": "User 1 Re-login"})
    data_2 = resp.json()
    token_2 = data_2['access_token']
    
    p("Verifying User 1 PREVIOUS token is now UNUSABLE due to eviction")
    resp = requests.get(f"{BASE_URL}/devices", headers={"Authorization": f"Bearer {token_1}"})
    print("User 1 (Old Token) access status (should be 401):", resp.status_code, resp.json())
    
    p("Verifying User 1 NEW token works")
    resp = requests.get(f"{BASE_URL}/devices", headers={"Authorization": f"Bearer {token_2}"})
    print("User 1 (New Token) access status (should be 200):", resp.status_code)


if __name__ == '__main__':
    run_test()
