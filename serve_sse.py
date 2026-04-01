from weather import mcp

def main():
    print("Starting FastMCP over SSE...")
    # Initialize and run the server using SSE transport
    mcp.run(transport="sse")

if __name__ == "__main__":
    main()
