-module(book_vm).
-export([process_count/0]).
process_count() -> erlang:system_info(process_count).
