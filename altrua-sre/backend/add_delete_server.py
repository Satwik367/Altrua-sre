
file_path = r"E:\altrua-sre\frontend\src\CloudFleet.jsx"
with open(file_path, "r") as f: content = f.read()

delete_server = """  const deleteServer = async (id) => {
    if (!window.confirm("Remove this server?")) return;
    try {
      const res = await fetch(`http://localhost:8000/api/v1/cloud/servers/${id}`, {
        method: "DELETE",
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (res.ok) fetchData();
    } catch (e) {
      console.error(e);
    }
  };

  const fetchData = async () => {"""

content = content.replace("  const fetchData = async () => {", delete_server)

with open(file_path, "w") as f: f.write(content)
print("Added deleteServer to CloudFleet.jsx")

