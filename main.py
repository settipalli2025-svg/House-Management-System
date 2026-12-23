from database import create_tables

def main():
    create_tables()

    print("WELCOME TO HOUSE MANAGEMENT SYSTEM")
    print("1. Expense Management")
    print("2. Task Management")
    print("3. Inventory Management")
    print("4. Bill Management")
    print("5. Exit")

if __name__ == "__main__":
    main()