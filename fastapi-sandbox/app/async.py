import asyncio


async def task_1():
    await asyncio.sleep(2)
    return "Result 1"


async def task_2():
    await asyncio.sleep(3)
    return "Result 2"


async def main():
    results = await asyncio.gather(task_1(), task_2())

    print(results)


asyncio.run(main())


async def task_t_1():
    await asyncio.sleep(2)
    return "Result 1"


async def task_t_2():
    await asyncio.sleep(3)
    return "Result 2"


async def main_t():

    t1 = asyncio.create_task(task_t_1())
    t2 = asyncio.create_task(task_t_2())

    print("Tasks started")

    result1 = await t1
    result2 = await t2

    print(result1)
    print(result2)


asyncio.run(main_t())


async def task_g_1():
    await asyncio.sleep(2)
    print("Task 1 completed")


async def task_g_2():
    await asyncio.sleep(3)
    print("Task 2 completed")


async def main_g():

    async with asyncio.TaskGroup() as tg:
        tg.create_task(task_g_1())
        tg.create_task(task_g_2())

    print("All tasks completed")


asyncio.run(main_g())
