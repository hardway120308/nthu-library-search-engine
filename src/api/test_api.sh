echo -e "test single book query api\n"
curl http://127.0.0.1:8000/api/book?source_id=source_id1

echo -e "\ntest search api\n"
curl http://127.0.0.1:8000/api/search?keyword=test
